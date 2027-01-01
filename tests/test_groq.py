"""Verify the temporary two-model pilot without network calls or provider credentials."""
import json
from itertools import product

import pytest

from crossword import pilot, report
from crossword.contracts import PlayerView, Trial
from crossword.inference import Completion, InferenceFailure, quota_headers
from crossword.storage import Settings


def test_limits_keep_only_numeric_counters():
    assert quota_headers({"authorization": "private", "retry-after": "3",
                          "x-ratelimit-limit-tokens": "8000",
                          "x-ratelimit-remaining-requests": "99",
                          "x-ratelimit-reset-tokens": "1m"}) == {
        "retry_seconds": 3, "tpm": 8000, "requests_left": 99}


@pytest.mark.parametrize("failure", ["HTTP_429", "HTTP_401", "finish_length"])
def test_rate_limit_can_retry_but_auth_and_truncated_answers_never_reroll(
        tmp_path, monkeypatch, failure):
    import crossword.storage as storage

    monkeypatch.setattr(storage, "ROOT", tmp_path)
    pauses = []
    monkeypatch.setattr(pilot.time, "sleep", pauses.append)
    attempts = []
    limits = {"tpm": 8000, "rpd": 100, "requests_left": 90, "tokens_left": 7500}

    def fake_completion(*args):
        attempts.append(1)
        if len(attempts) == 1:
            if failure == "finish_length":
                return Completion(None, "length", 120, 1024, limits)
            raise InferenceFailure(failure, {"retry_seconds": 12})
        return Completion("GOLD", "stop", 120, 8, limits)

    monkeypatch.setattr(pilot, "complete", fake_completion)
    settings = Settings(api_key="test", model="fake", base_url="offline")
    view = PlayerView(persona="sports_fan", topic="sports", clue="Prize", pattern="____", news=())
    rows = [(1, "direct", "no_news", view, "GOLD")]
    if failure == "HTTP_401":
        with pytest.raises(SystemExit, match="401"):
            pilot.paced_groq(settings, rows, tmp_path, {}, False)
    else:
        pilot.paced_groq(settings, rows, tmp_path, {}, False)
    trial = Trial.model_validate_json((tmp_path / "1-direct-no_news.json").read_bytes())
    if failure == "HTTP_429":
        assert len(attempts) == 2
        assert pauses[0] >= 12
        assert trial.correct is True
    else:
        assert len(attempts) == 1
        assert trial.error == failure
        assert trial.correct is None


def fake_run(folder, model, missing):
    folder.mkdir()
    (folder / "manifest.json").write_text(
        json.dumps({"model": model, "prompts": "same", "corpus": "same"}), encoding="utf-8")
    with (folder / "calls.jsonl").open("w", encoding="utf-8") as log:
        for i, s, c in product(range(1, 7), pilot.STYLES, pilot.CONDITIONS):
            key = f"{i}-{s}-{c}"
            failed = missing and key == "1-direct-no_news"
            trial = Trial(item=i, style=s, condition=c, model=model, seconds=.2,
                          guess=None if failed else "", correct=None if failed else False,
                          error="finish_length" if failed else None)
            (folder / (key + ".json")).write_text(trial.model_dump_json(), encoding="utf-8")
            log.write(json.dumps(dict(key=key, error=trial.error, seconds=.2,
                                      usage=dict(prompt_tokens=10, completion_tokens=1024 if failed else 1),
                                      utc="2026-12-31T12:00:00+00:00")) + "\n")


def test_comparison_keeps_incomplete_call_cost_and_excludes_missing_pair(tmp_path):
    left, right = tmp_path / "left", tmp_path / "right"
    fake_run(left, "A", True)
    fake_run(right, "B", False)
    report_data = report.compare_runs(left, right)
    assert report_data["paired"]["both_wrong"] == 35
    assert report_data["paired"]["unavailable"] == 1
    assert report_data["models"]["A"]["operations"]["tokens"]["completion_tokens"] == 1059
    assert report_data["models"]["A"]["operations"]["first_attempts_with_errors"] == 1
    (right / "manifest.json").write_text('{"model":"B","prompts":"different"}', encoding="utf-8")
    with pytest.raises(ValueError, match="identical"):
        report.compare_runs(left, right)
