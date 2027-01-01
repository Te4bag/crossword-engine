"""Offline tests use synthetic article text, never held-out news or a live key."""
import json
from collections import Counter
from datetime import date
from itertools import product

import pytest

from crossword import news, pilot
from crossword.contracts import Trial
from crossword.fixtures import PAIRS, cases
from crossword.inference import Completion
from crossword.report import paired, summarize
from crossword.storage import Settings

LINK = news.ORIGIN + "/news/example/"
DAY = news.DEV_DAY


def markdown(link=LINK, stamp="2026-12-16T03:01:00+05:30", body="Full report."):
    return f"""---
canonical: "{link}"
language: "en-IN"
site: "AllIndia.news"
published: "{stamp}"
updated: "{stamp}"
---

# A sample headline

## Regular mode

{body} [1]

## Student mode

Shorter version.

## Sources

1. Reference
"""


def test_full_regular_edition_and_duplicate_filter():
    a = news.parse_story(markdown(), LINK, DAY, "sports")
    assert a.body == "Full report."
    assert news.distinct([a, a]) == [a]


@pytest.mark.parametrize("text,reason", [
    (markdown(stamp="2026-12-17T00:00:05+05:30"), "off-day"),
    (markdown().replace('updated: "2026-12-16', 'updated: "2026-12-17'), "off-day updated"),
    (markdown(link="https://example.com/"), "canonical"),
    (markdown(body="Preview…"), "truncated"),
    (markdown().split("## Student")[0], "incomplete"),
    (markdown(stamp="2026-12-16T20:30:05"), "off-day"),
])
def test_reject_unusable_stories(text, reason):
    with pytest.raises(ValueError, match=reason):
        news.parse_story(text, LINK, DAY, "sports")


def test_other_dates_are_blocked_before_network_access():
    with pytest.raises(ValueError, match="development day"):
        news.AllIndia().collect(date(2026, 12, 29))


def test_snapshot_replay_detects_tampering(tmp_path):
    original = news.parse_story(markdown(), LINK, DAY, "sports")
    data = news.snapshot([original])
    path = tmp_path / "fixture.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    assert news.replay(path) == [original]
    data["articles"][0]["body"] = "changed"
    path.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(ValueError, match="checksum"):
        news.replay(path)


def fixture_articles():
    articles = []
    for i, (slug, _, evidence, _, _) in enumerate(PAIRS):
        link = news.ORIGIN + "/news/" + slug + "/"
        topic = ("sports", "entertainment", "current_affairs")[i // 2]
        articles.append(news.parse_story(markdown(link, body=evidence), link, DAY, topic))
    return articles


def test_matched_design_keeps_answers_private_and_topics_balanced():
    articles = fixture_articles()
    rows = pilot.design(articles)
    assert len(rows) == 36
    assert rows == pilot.design(articles)
    assert {(i, s, c) for i, s, c, _, _ in rows} == set(
        product(range(1, 7), pilot.STYLES, pilot.CONDITIONS))
    assert Counter(c.article.topic for c in cases(articles)) == {
        "sports": 2, "entertainment": 2, "current_affairs": 2}
    for _, _, c, view, _ in rows:
        public = json.loads(pilot.messages(view)[1]["content"])
        assert not {"answer", "style", "condition", "evidence", "source"} & public.keys()
        assert len(view.news) == (0 if c == "no_news" else 6)
        assert sum(a.body is not None for a in view.news) == (2 if c == "permitted" else 0)


def test_paired_comparisons_exclude_missing_responses():
    assert paired([(True, True), (False, True), (False, False), (True, False), (None, True)]) == {
        "both_correct": 1, "improved": 1, "both_wrong": 1, "worsened": 1, "unavailable": 1}
    failure = Trial(item=1, model="fake", style="direct", condition="no_news",
                    guess=None, correct=None, seconds=90, error="TimeoutError")
    result = summarize([failure])
    assert result["observed"] == {"correct": 0, "n": 0}
    assert result["latency_seconds"] is None
    assert result["no_news_to_headlines"]["unavailable"] == 12


@pytest.mark.parametrize("response,guess,correct", [
    ("PASS", "", False), ("Explanation here.", None, None), ("timeout", None, None)])
def test_infrastructure_failure_is_not_a_miss_and_replay_is_offline(
        monkeypatch, tmp_path, response, guess, correct):
    import crossword.storage as storage

    monkeypatch.setattr(storage, "ROOT", tmp_path)
    calls = []

    def fake_infer(*args):
        calls.append(1)
        if response == "timeout":
            raise TimeoutError()
        return Completion(response, "stop")

    monkeypatch.setattr(pilot, "complete", fake_infer)
    settings = Settings(api_key="dummy-test-secret", model="fake", base_url="offline")
    row = pilot.design(fixture_articles())[0]
    trial = pilot.run_one(settings, "fake", row, tmp_path)
    assert (trial.guess, trial.correct) == (guess, correct)
    assert pilot.run_one(settings, "fake", row, tmp_path) == trial
    assert len(calls) == 1
    assert "dummy-test-secret" not in (tmp_path / "calls.jsonl").read_text(encoding="utf-8")
    pilot.run_one(settings, "fake", row, tmp_path, retry_errors=True)
    assert len(calls) == (2 if correct is None else 1)


def test_complete_pilot_detects_saturation_and_indirect_gain():
    rows = []
    for item, style, condition, _, answer in pilot.design(fixture_articles()):
        correct = condition == "permitted" or style == "direct"
        rows.append(Trial(model="fake", item=item, condition=condition, style=style,
                          correct=correct, guess=answer if correct else "", seconds=item,
                          prompt_tokens=10, completion_tokens=1))
    report = summarize(rows)
    assert report["observed"] == {"correct": 24, "n": 36}
    assert report["indirect_to_direct"]["permitted"]["both_correct"] == 6
    assert report["indirect_to_direct"]["no_news"]["improved"] == 6
    assert report["headlines_to_permitted"]["improved"] == 6
    assert report["no_news_to_headlines"]["improved"] == 0
    assert report["latency_seconds"] == {"median": 3.5, "p95": 6, "max": 6}
    assert report["tokens_reported"] == {"prompt_tokens": 360, "completion_tokens": 36}
