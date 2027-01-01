"""Batch 3 offline checks using invented stories and the published results."""
import csv
import json
from datetime import date
from types import SimpleNamespace

import pytest

from crossword import ablation, ablation_report, baseline, game
from crossword.contracts import PlayerView, reading_pack
from crossword.news import DEV_DAY


@pytest.fixture
def articles():
    return [SimpleNamespace(source=SimpleNamespace(title=t), body=b, topic=k)
            for t, b, k in [("Match", "The team won.", "sports"),
                            ("Film", "A new release.", "entertainment")]]


def view(articles, persona="sports_fan", pattern="_E__"):
    return PlayerView(persona=persona, topic="sports", clue="Winning group", pattern=pattern,
                      news=reading_pack(tuple(articles), persona, "permitted"))


def test_player_date_changes_only_the_date_in_the_development_prompt(articles):
    original = game.player_messages(view(articles), DEV_DAY)
    other = game.player_messages(view(articles), date(2027, 1, 1))
    assert "16 December 2026, India" in original[0]["content"]
    assert other[0]["content"] == original[0]["content"].replace("16 December 2026", "1 January 2027")
    assert other[1] == original[1]


def test_crossing_mask_changes_only_the_pattern_and_preserves_the_input(articles):
    state = view(articles)
    arms = ablation.variants(state, DEV_DAY, articles)
    expected = json.loads(arms["A"][1]["content"])
    assert expected["pattern"] == state.pattern == "_E__"
    expected["pattern"] = "____"
    assert arms["masked"][0] == arms["A"][0]
    assert json.loads(arms["masked"][1]["content"]) == expected
    assert "masked" not in ablation.variants(view(articles, pattern="____"), DEV_DAY, articles)


def test_access_and_label_are_the_only_differences_in_the_four_conditions(articles):
    arms = ablation.variants(view(articles), DEV_DAY, articles)
    expected = json.loads(arms["A"][1]["content"])
    assert expected["news"] == [{"headline": "Match", "body": "The team won."}, {"headline": "Film"}]
    assert expected["topic"] == "sports"
    for arm in "ABCD":
        assert arms[arm][0] == arms["A"][0]
        actual = json.loads(arms[arm][1]["content"])
        if arm in "BD":
            assert "persona" not in actual
            actual["persona"] = "sports_fan"
        if arm in "CD":
            assert actual["news"][1].pop("body") == "A new release."
        assert actual == expected


def test_identical_full_unlabelled_requests_share_one_response(articles):
    first = ablation.variants(view(articles), DEV_DAY, articles)
    second = ablation.variants(view(articles, "entertainment_fan"), DEV_DAY, articles)
    identical = {k for k in first if baseline.request_signature(first[k]) ==
                 baseline.request_signature(second[k])}
    assert identical == {"D"}


def test_changed_article_order_is_rejected(articles):
    with pytest.raises(ValueError, match="Reading order"):
        ablation.variants(view(articles), DEV_DAY, articles[::-1])


def test_over_budget_experiment_stops_before_provider_call(monkeypatch, tmp_path):
    monkeypatch.setattr(ablation, "RUNS", tmp_path)
    monkeypatch.setattr(ablation, "DAILY_NEURONS", 1)
    monkeypatch.setattr(baseline, "recorded_request", lambda *args: pytest.fail("Provider called"))
    prompt = game.player_messages(view([]), DEV_DAY)
    with pytest.raises(ValueError, match="Insufficient projected capacity"):
        ablation.collect([], {"one": prompt}, {}, live=True)


def test_pair_counts_exclude_ineligible_and_unavailable_but_score_pass():
    records = {"ok": dict(guess="TEAM", error=None), "miss": dict(guess="TEA", error=None),
               "pass": dict(guess="", error=None), "bad": dict(error="malformed")}
    states = [dict(answer="TEAM", requests=req) for req in [
        {"A": "ok"}, {"A": "miss", "masked": "pass"}, {"A": "ok", "masked": "bad"},
        {"A": "ok", "masked": "miss"}, {"A": "miss", "masked": "ok"}]]
    rows = ablation_report.score(states, records)
    assert rows[1]["masked_guess"] == "PASS"
    assert rows[2]["masked_correct"] is None
    assert ablation_report.contrast(rows, "masked", "A") == dict(
        eligible=4, scored=3, improved=1, worsened=1, both_correct=0, both_wrong=1,
        unavailable=1, changed_guesses=3, change_pp=0)


def test_published_pairs_match_all_original_attempts_and_unique_request_counts():
    def read(path):
        with path.open(encoding="utf-8", newline="") as f:
            return list(csv.DictReader(f))

    out = ablation_report.OUT
    original = ablation.load(out.parent / "b2/dev-1.json")
    attempts = {(p["persona"], n): a for p in original["plays"]
                for n, a in enumerate(p["attempts"], 1)}
    rows = read(out / "attempts.csv")
    calls = read(out / "requests.csv")
    assert len(rows) == len(attempts) == 24
    for r in rows:
        a = attempts.pop((r["persona"], int(r["turn"])))
        assert (r["word"], r["A_guess"]) == (a["word"], a["guess"])
        assert bool(r["masked_id"]) == bool(r["pattern"].strip("_"))
    assert len(calls) == len({c["request_id"] for c in calls}) == 105
    assert sum(int(c["uses"]) for c in calls) == 24 * 4 + 17
    assert sum(c["condition"] == "D" for c in calls) == 16
