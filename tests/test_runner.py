"""The runner tests use example.org fixtures and never invoke an external provider."""
import json
from types import SimpleNamespace

import pytest

import check_puzzle
from crossword import baseline, development, game, inference, learning, rounds, runner, storage


@pytest.fixture
def directory(tmp_path, monkeypatch):
    monkeypatch.setattr(storage, "ROOT", tmp_path)
    monkeypatch.setattr(inference, "complete", lambda *args:pytest.fail("Unexpected provider request"))
    return tmp_path / "offline"


def test_five_rounds_lock_the_reference_and_resume_without_a_sixth_update(directory, monkeypatch):
    final = runner.run(directory)
    report = runner.read(directory / "improvement.json")
    journal = runner.read(directory / "journal.json")
    assert report["scope"] == "synthetic"
    assert journal["pending"] is None
    assert final["rounds"] == len(journal["rounds"]) == len(report["rounds"]) == 5
    assert final["frozen"] == learning.prior()
    assert final["adaptive"] != final["frozen"]
    assert final["player"]["turns"] == sum(r["attempts"] for r in report["rounds"])
    assert final["player"]["neurons"] == 0
    assert report["rounds"][0]["predictions"]["frozen"]["changed"] == []
    assert [r["day"] for r in report["rounds"]] == [d.isoformat() for d in runner.SYNTHETIC]
    for i,r in enumerate(report["rounds"]):
        assert r["assignments"] == 2 ** r["adjustable"]
        assert set(r["predicted_ranges"]) == set(game.LIMITS)
        assert r["attempts"] == sum(p["attempts"] for p in r["scores"].values())
        if i:
            assert r["before"] == report["rounds"][i-1]["after"]
        puzzle = runner.read(directory/"dates"/r["day"]/"puzzle.json")
        assert check_puzzle.check(puzzle) == []
    monkeypatch.setattr(runner, "turn", lambda *a:pytest.fail("Replayed turn requested"))
    monkeypatch.setattr(rounds, "complete", lambda *a,**kw:pytest.fail("Duplicate update"))
    assert runner.run(directory) == final
    assert runner.read(directory / "improvement.json") == report
    journal["rounds"].pop()
    storage.save(directory / "journal.json", journal)
    with pytest.raises(ValueError, match="Final summary differs"):
        runner.run(directory)


def test_provider_receives_only_unlabelled_permitted_reading(directory, monkeypatch):
    captured = []

    def observe(prompts):
        captured.append(json.loads(prompts[1]["content"]))
        return '{"guess":"PASS"}'

    monkeypatch.setattr(runner, "synthetic_response", observe)
    result = runner.run(directory)
    assert result["player"]["turns"] == 5 * sum(game.LIMITS.values())
    assert len(captured) == result["player"]["turns"]
    offset = 0
    for day in runner.SYNTHETIC:
        articles = runner.synthetic_build(day)["articles"]
        for persona, limit in game.LIMITS.items():
            expected = {a.body for a in articles if persona == a.topic + "_fan"}
            for data in captured[offset:offset+limit]:
                assert set(data) == {"attribution", "clue", "pattern", "topic", "news"}
                assert {r["body"] for r in data["news"] if "body" in r} == expected
                assert {r["headline"] for r in data["news"]} == {a.source.title for a in articles}
            offset += limit


def test_midplay_restart_uses_the_saved_first_response(directory, monkeypatch):
    original = runner.turn
    location = directory/"dates"/"2001-01-01"/"sports_fan"/"1.json"
    calls = []
    def interrupt(*args):
        calls.append(args[1])
        if len(calls) == 2:
            raise InterruptedError("before sending turn two")
        return original(*args)
    monkeypatch.setattr(runner, "turn", interrupt)
    with pytest.raises(InterruptedError):
        runner.run(directory)
    first = location.read_bytes()
    assert not runner.read(directory/"journal.json")["rounds"]
    monkeypatch.setattr(runner, "turn", original)
    count = []
    respond = runner.synthetic_response
    def observe(prompts):
        count.append(1)
        return respond(prompts)
    monkeypatch.setattr(runner, "synthetic_response", observe)
    result = runner.run(directory)
    assert location.read_bytes() == first
    assert len(count) == result["player"]["turns"] - 1


def test_crash_after_update_reconstructs_the_improvement_log(directory, monkeypatch):
    complete = rounds.complete
    def interrupt(*args, **kwargs):
        complete(*args, **kwargs)
        raise InterruptedError("after atomic update")
    monkeypatch.setattr(rounds, "complete", interrupt)
    with pytest.raises(InterruptedError):
        runner.run(directory)
    assert len(runner.read(directory/"journal.json")["rounds"]) == 1
    assert not (directory/"improvement.json").exists()
    monkeypatch.setattr(rounds, "complete", complete)
    runner.run(directory)
    log = runner.read(directory/"improvement.json")["rounds"]
    assert [r["round"] for r in log] == [1,2,3,4,5]
    assert log[-1]["cumulative_attempts"] == sum(r["attempts"] for r in log)


@pytest.mark.parametrize("failure", ["pending", "malformed"])
def test_uncertain_or_malformed_call_is_never_retried_or_scored(directory, monkeypatch, failure):
    calls = []
    def broken(prompts):
        calls.append(1)
        if failure == "pending":
            raise InterruptedError("unknown provider outcome")
        return '{"guess":"TWO WORDS"}'
    monkeypatch.setattr(runner, "synthetic_response", broken)
    with pytest.raises((InterruptedError, RuntimeError)):
        runner.run(directory)
    with pytest.raises(RuntimeError, match=failure):
        runner.run(directory)
    assert len(calls) == 1
    journal = runner.read(directory/"journal.json")
    assert journal["pending"]["round"] == 1
    assert journal["rounds"] == []


def test_missing_wording_blocks_before_play_or_update(directory, monkeypatch):
    generate = runner.synthetic_build
    def incomplete(day):
        data = generate(day)
        data["variants"][data["words"][0].id] = {}
        return data
    monkeypatch.setattr(runner, "synthetic_build", incomplete)
    with pytest.raises(ValueError, match="Missing or repeated clue"):
        runner.run(directory)
    assert not (directory/"journal.json").exists()
    assert not (directory/"improvement.json").exists()


def test_quota_and_scope_guards_stop_before_any_new_call(directory):
    runner.authorize(0, 0, runner.reserve([]))
    with pytest.raises(RuntimeError, match="capacity"):
        runner.authorize(0, 9999, runner.reserve([]))
    with pytest.raises(RuntimeError, match="call cap"):
        runner.authorize(120, 0, runner.reserve([]))
    with pytest.raises(ValueError, match="Synthetic"):
        runner.run(directory, live=True)
    with pytest.raises(ValueError, match="Development"):
        runner.run(directory, scope="development")
    assert not directory.exists()


def test_synthetic_creator_to_journal_with_fake_cloudflare_transport(directory, monkeypatch):
    from test_training_build import install_synthetic_creator
    from crossword import training_build
    creator = install_synthetic_creator(monkeypatch, runner.SYNTHETIC)
    monkeypatch.setattr(runner, "synthetic_build", lambda day:training_build.build(
        day, directory, seed=runner.SEED, live=False))
    monkeypatch.setattr(storage.Settings, "load", lambda *args, **kwargs:SimpleNamespace(model=development.PLAYER))
    calls = []
    def fake_cloudflare(settings, model, prompts, options):
        assert model == development.PLAYER and options == baseline.OPTIONS
        assert "persona" not in json.loads(prompts[1]["content"])
        calls.append(1)
        return inference.Completion('{"guess":"PASS"}', "stop", 120, 6, neurons=1.23)
    monkeypatch.setattr(inference, "complete", fake_cloudflare)
    monkeypatch.setattr(runner, "turn", lambda prompts,path,scope,live:
                        baseline.recorded_request(prompts, path, live=True))
    result = runner.run(directory)
    assert creator.calls.count("generate") >= 5
    assert creator.calls.count("review") >= 5
    assert len(calls) == 5 * sum(game.LIMITS.values())
    assert result["player"]["neurons"] == pytest.approx(1.23*len(calls))
    assert runner.run(directory) == result
    assert len(calls) == result["player"]["turns"]
