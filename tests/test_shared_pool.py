"""Synthetic evidence, bounded pool selection and unattended replay. No network."""
from datetime import datetime, timezone
import json
from types import SimpleNamespace

import pytest

import check_puzzle
from crossword import (daily_pool, game, grid, inference, learning, optimizer,
                       pool_selection, runner, storage, training_build)
from crossword.contracts import Article, Source


def stories(day):
    names = ("Cedar Trailer", "Dover Wicket", "Maple Album", "River Budget", "Forest Medal",
             "Copper Merger", "Violet Actor", "Silver Singer", "Amber Ticket", "Bronze Harbor")
    return [Article(
        published_at=datetime(day.year, day.month, day.day, tzinfo=timezone.utc),
        topic=grid.TOPICS[i % 3],
        source=Source(title=f"{name if i%2 else 'Local group'} opens a venue near Kingston {i}",
                      published_date=day, url=f"https://example.org/{day}/{i}"),
        body=f"{name} opens a music venue in Kingston on Friday.") for i, name in enumerate(names)]


class OptionalWording:
    def __init__(self, fail=False):
        self.calls = []
        self.fail = fail

    def ask(self, kind, request):
        assert kind == "generate", "No reviewer or repair requests expected"
        records = json.loads(request[0][1]["content"])
        assert 1 <= len(records) <= 4
        self.calls.append(list(records))
        if self.fail:
            raise RuntimeError("generation unavailable")
        result = {}
        for key, row in records.items():
            text = row["evidence"][0].replace(row["answer"].title(), "____")
            result[key] = dict(direct=text, indirect="Unsupported result in 2099 at the venue")
        return result


@pytest.fixture
def offline(tmp_path, monkeypatch):
    monkeypatch.setattr(storage, "ROOT", tmp_path)
    monkeypatch.setattr(training_build, "TRAINING_DAYS", runner.SYNTHETIC)
    monkeypatch.setattr(inference, "complete", lambda *a, **k:pytest.fail("Unexpected inference"))
    monkeypatch.setattr(training_build, "_collect",
                        lambda day, directory, offset, live:stories(day) if not offset else [])
    return tmp_path


def test_good_sibling_survives_and_masks_reconstruct_source(offline):
    articles = stories(runner.SYNTHETIC[0])
    catalog = daily_pool.catalog_for(articles)
    api = OptionalWording()
    events = daily_pool.add_wording(catalog, runner.SEED, api, offline)
    assert len(events) == len(api.calls) == 4
    assert any(v["origin"] == "generated" for _, choices in catalog.values() for v in choices)
    for option, choices in catalog.values():
        assert all(v["style"] == "direct" and "2099" not in v["text"] for v in choices)
        for v in choices:
            source = option.article.source.title if v["origin"] == "headline" else option.article.body
            assert v["text"].replace("_" * len(option.answer), option.answer.title()).lower() == source.lower()


@pytest.mark.parametrize("clue", [
    "Two producers made it for the West Coast showcase.",
    "The director of the film spoke about the shortlist.",
    "____ Malik took three wickets for 31 runs.",
])
def test_detached_reference_or_bare_statistic_is_not_offered(clue):
    assert not daily_pool.standalone(clue, "Malik leads club to victory")


def test_discard_duplicate_answer_sets_and_preserve_per_persona_ranges(offline, monkeypatch):
    api = OptionalWording(fail=True)
    monkeypatch.setattr(training_build, "_client", lambda *args:api)
    day = runner.SYNTHETIC[0]
    result = daily_pool.build(day, offline, seed=42)
    pool = result["candidates"]
    assert 2 <= len(pool) <= 6
    assert len({pool_selection.identifier(g) for g in pool}) == len(pool)
    assert len(api.calls) == 1
    assert result == daily_pool.build(day, offline, seed=42)
    assert len(api.calls) == 1, "A failed optional batch must never be retried"
    for g in pool:
        runner.validate_grid(g, result["articles"], day)
        assert all(len(v) == 1 for v in g["variants"].values())
    comparison = pool_selection.compare(pool, result["articles"], *([learning.prior()] * 3), 42)
    vectors = {tuple(row["available"].values()) for row in comparison["candidates"]}
    assert len(vectors) > 1, "Expected different answer availability across grids"
    assert comparison["pool_assignments"] == len(pool)
    assert comparison["adaptive"] == comparison["frozen"]["selection"]
    assert not comparison["previous"]["changes"]["decision_changed"]
    for p in game.LIMITS:
        expected = [optimizer.rank(g["words"], result["articles"], g["variants"],
                                   learning.prior(), 42)[0]["readers"][p]["expected_score"] for g in pool]
        assert comparison["ranges"][p]["expected_score"] == [min(expected), max(expected)]


def test_single_grid_and_relaxed_mix_remain_usable_after_bounded_expansion(offline, monkeypatch):
    day = runner.SYNTHETIC[0]
    articles = [a.model_copy(update={"topic":"sports"}) for a in stories(day)[:8]]
    offsets = []
    def collect(day, folder, offset, live):
        offsets.append(offset)
        return articles[:2] if not offset else articles[2:]
    monkeypatch.setattr(training_build, "_collect", collect)
    monkeypatch.setattr(training_build, "_client", lambda *args:OptionalWording(fail=True))
    catalog = daily_pool.catalog_for
    def single_answer_per_story(corpus):
        return {k:(o,v) for k,(o,v) in catalog(corpus).items()
                if o.answer == o.article.body.split()[1].upper()}
    monkeypatch.setattr(daily_pool, "catalog_for", single_answer_per_story)
    result = daily_pool.build(day, offline, seed=42)
    assert offsets == [0, 7]
    only, = result["candidates"]
    assert len(only["words"]) == 8
    runner.validate_grid(only, articles, day)


def test_five_candidate_first_rounds_log_selection_updates_and_replay(offline, monkeypatch):
    api = OptionalWording()
    monkeypatch.setattr(training_build, "_client", lambda *args:api)
    monkeypatch.setattr(runner, "synthetic_build", lambda day:daily_pool.build(day, offline, seed=runner.SEED))
    final = runner.run(offline)
    log = runner.read(offline/"improvement.json")["rounds"]
    assert len(log) == final["rounds"] == 5
    assert 5 <= len(api.calls) <= 20
    assert final["adaptive"] != final["frozen"] == learning.prior()
    for i, r in enumerate(log):
        assert r["grid_count"] == len(r["candidates"]) > 1
        assert sum(g["assignments"] for g in r["candidates"]) == r["pool_assignments"]
        for name in ("adaptive", "frozen", "previous"):
            assert r["selections"][name]["grid_id"] in {g["grid_id"] for g in r["candidates"]}
        puzzle = runner.read(offline/"dates"/r["day"]/"puzzle.json")
        assert check_puzzle.check(puzzle) == []
        assert {w["answer"]:w["clue"] for w in puzzle["words"]} == r["selections"]["adaptive"]["clues"]
        actual = r["learning_effect"]["latest_update_changed_selection"]
        assert actual == (r["predictions"]["previous"]["changes"]["decision_changed"] if i else None)
        assert r["attempts"] == sum(len(p["attempts"]) for p in puzzle["plays"])
        if i:
            assert log[i-1]["after"] == r["before"]
    monkeypatch.setattr(runner, "synthetic_build", lambda day:pytest.fail("Rebuilt a saved pool"))
    assert runner.run(offline) == final


def test_pending_pool_protects_even_the_unplayed_alternative(offline, monkeypatch):
    def stop(*args):
        raise InterruptedError("before play")
    monkeypatch.setattr(runner, "play_day", stop)
    with pytest.raises(InterruptedError):
        runner.run(offline)
    pending = runner.read(offline/"journal.json")["pending"]
    path = offline/"dates"/pending["day"]/"build.json"
    snapshot = runner.read(path)
    selected = set(pending["comparison"]["adaptive"]["answers"])
    unused = next(g for g in snapshot["data"]["candidates"]
                  if {w["answer"] for w in g["words"]} != selected)
    first = unused["words"][0]["id"]
    unused["variants"][first]["indirect"] = "Changed wording"
    snapshot["hash"] = storage.fingerprint(snapshot["data"])
    storage.save(path, snapshot)
    with pytest.raises(ValueError, match="Pending pool changed"):
        runner.run(offline)


def test_change_log_compares_shared_answers_even_when_positions_change():
    delta = pool_selection.changes(dict(clues={"ALPHA":"First", "BETA":"Second"}),
                                   dict(clues={"BETA":"Reworded", "GAMMA":"Third"}))
    assert delta == dict(added=["GAMMA"], removed=["ALPHA"], decision_changed=True,
                         wording={"BETA":dict(before="Second", after="Reworded")})


def test_recorded_generation_honours_headers_and_never_rerolls(offline, monkeypatch):
    day = runner.SYNTHETIC[0]
    api = OptionalWording()
    monkeypatch.setattr(training_build, "_qualification", lambda:[])
    monkeypatch.setattr(storage.Settings, "load", lambda *a, **k:
                        SimpleNamespace(model=training_build.development.CREATOR))
    def complete(settings, model, prompts, options, **kwargs):
        result = api.ask("generate", (prompts, options["response_format"]))
        # Only enough reported headroom for subsequent dates. Stop optional calls.
        return inference.Completion(json.dumps(result), "stop", total_tokens=1100,
                                   limits=dict(requests_left=64, rpd=100, tpm=8000))
    monkeypatch.setattr(inference, "complete", complete)
    result = daily_pool.build(day, offline, seed=42, live=True)
    assert result["diagnostics"]["requests"] == len(api.calls) == 1
    assert result["diagnostics"]["tokens"] == 1100
    assert "protected allocation" in result["diagnostics"]["optional"][-1]["reason"]
    assert daily_pool.build(day, offline, seed=42) == result
    assert len(api.calls) == 1
