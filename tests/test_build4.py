"""Batch 4a offline regression checks. No project snapshots, API keys or provider access."""
from datetime import date, datetime, timezone

import pytest

from crossword import budget, build4, facts, grid
from crossword.contracts import Article, Source


@pytest.fixture
def article():
    return Article(source=Source(title="Cup match", url="https://example.org/match",
                                 published_date=date(2026, 12, 16)),
                   topic="sports", published_at=datetime(2026, 12, 16, tzinfo=timezone.utc),
                   body="India won the cup in May. The score was 2.5 points.\n\nThe trophy went to Delhi.")


@pytest.fixture
def raw():
    return dict(answer="CUP", kind="common", facts=[1], direct="Prize won by India",
                indirect="Trophy secured in May")


def test_same_verified_fact_is_eligible_for_review(article, raw):
    pair = facts.certify(article, raw)
    assert len(pair.spans) == 1
    start, end = pair.spans[0]
    assert article.body[start:end] == pair.entry.candidate.evidence == "India won the cup in May."
    assert facts.sentences(article)[2][2] == "The score was 2.5 points."
    assert facts.certify(article, dict(raw, facts=[1, 3])).entry.answer == "CUP"


@pytest.mark.parametrize("changes,problem", [
    ({"facts": [99]}, "invalid local fact ID"),
    ({"facts": [2]}, "absent from cited facts"),
    ({"indirect": "Prize won by India"}, "identical"),
    ({"direct": "C u p presented to India"}, "contains the answer")])
def test_structural_rejections_are_explicit(article, raw, changes, problem):
    _, pair, reason = facts.parse_story(article, [dict(raw, **changes)])[0]
    assert pair is None and problem in reason


def test_answer_aware_review_excludes_human_labels_and_status(article, raw):
    pair = facts.certify(article, raw)
    prompt, _ = facts.challenge([pair])
    assert '"answer":"CUP"' in prompt[1]["content"]
    assert "accepted" not in prompt[1]["content"] and "expected" not in prompt[1]["content"]


def test_review_failure_cannot_trigger_quality_repair(article, raw, tmp_path, monkeypatch):
    monkeypatch.setattr(build4, "RUN", tmp_path)
    class Fake:
        def ask(self, kind, request):
            return {"p1": {"direct_check": "", "indirect_check": "verified date", "verdict": "outside"}}
    build = build4.Build(Fake(), 1)
    pair = facts.certify(article, raw)
    build.articles.append(article)
    build.pool[pair.key] = pair
    build.inspect([pair])
    assert build.verdicts[pair.key]["status"] == "malformed"
    assert build.next_repair() is None
    assert build.viable() == []


def test_genuine_rejection_allows_exactly_one_repair_per_source(article, raw, tmp_path, monkeypatch):
    monkeypatch.setattr(build4, "RUN", tmp_path)
    class Fake:
        def ask(self, kind, request):
            return {"p1": dict(direct_check="wrong person", indirect_check="ambiguous trophy",
                               verdict="role")}
    pair = facts.certify(article, raw)
    build = build4.Build(Fake(), 1)
    build.pool[pair.key] = pair
    build.articles.append(article)
    build.inspect([pair])
    assert build.verdicts[pair.key]["verdict"] == "role"
    assert build.next_repair() == article
    build.repaired.add(build4.url(article))
    assert build.next_repair() is None


def test_infrastructure_failure_is_never_a_semantic_rejection(article):
    class Fake:
        def ask(self, kind, request):
            raise budget.Stop("infrastructure", "HTTP_429")
    build = build4.Build(Fake(), 1)
    build.generate([article], "initial")
    assert build.events[0]["status"] == "infrastructure"
    assert build.next_repair() is None
    assert not build.rows


@pytest.mark.parametrize("count,cost", [(16, 100), (10, 3100)])
def test_preflight_checks_calls_and_token_reservation(count, cost):
    prior = [dict(phase="build1", total_tokens=cost)] * count
    with pytest.raises(budget.Stop, match="Phase"):
        budget.check(prior, "build1", 2500)


def test_no_feasible_layout_is_distinct_from_search_limit(article, raw):
    pair = facts.certify(article, raw)
    with pytest.raises(ValueError, match="No legal"):
        grid.arrange([pair.entry], seed=1, max_nodes=1)
    entries = []
    for i, answer in enumerate(("TRAILER", "WICKET", "ALBUM", "BUDGET", "MEDAL", "MERGER", "ACTOR", "SINGER")):
        story = article.model_copy(update=dict(
            source=Source(title=answer, url=f"https://example.org/{i}", published_date=date(2026, 12, 16)),
            topic=grid.TOPICS[i % 3], body=f"The report named {answer}."))
        entries.append(facts.certify(story, dict(raw, answer=answer, kind="name" if not i else "common")).entry)
    with pytest.raises(grid.SearchLimit):
        grid.arrange(entries, seed=42, max_nodes=1)
    assert len(grid.arrange(entries, seed=42, max_nodes=build4.MAX_NODES)) == 8


def test_one_expansion_and_three_repairs_are_hard_limits(monkeypatch):
    build = build4.Build(budget.Client("build1"), 1)
    build.repaired = {"one", "two", "three"}
    calls = []
    monkeypatch.setattr(build4, "expand", lambda live: calls.append(live) or [])
    assert not build.recover()
    assert not build.recover()
    assert calls == [False]


def test_wrong_day_never_reaches_creator(article):
    build = build4.Build(budget.Client("build1"), 1)
    other = article.source.model_copy(update={"published_date": date(2026, 12, 15)})
    with pytest.raises(ValueError, match="Wrong development day"):
        build.generate([article.model_copy(update={"source": other})], "initial")


def test_empty_or_extra_review_ids_do_not_produce_decisions(article, raw):
    pair = facts.certify(article, raw)
    with pytest.raises(ValueError, match="missing or extra"):
        facts.verdicts({"p2": {"verdict": "pass"}}, [pair])


def test_unsupported_citation_malformed_object_and_abstention_are_distinct(article, raw):
    assert facts.parse_story(article, [dict(raw, facts=[300])])[0][2] == "invalid local fact ID"
    with pytest.raises(ValueError, match="malformed candidate"):
        facts.parse_story(article, [{"answer": "CUP"}])
    assert facts.parse_story(article, []) == []


def test_published_gate_requires_source_quality_even_when_both_grids_are_legal():
    read = lambda name: budget.load(budget.OUT / (name + ".json"))
    summary = read("summary")
    labels = read("source_audit")
    history = read("history")
    assert len(history) == 37
    assert sum(r["status"] == "false_accept" for r in history) == 21
    for name in ("build1", "build2"):
        build = read(name)
        assert summary[name]["legal_grid"] is True
        assert len(build["selected"]) == 8
        assert sum(labels[w["key"]]["decision"] == "pass" for w in build["selected"]) == 4
        assert len(build["repaired"]) <= 3
        assert summary[name]["cost"]["calls"] <= 16
        assert summary[name]["cost"]["budgeted_tokens"] <= 32000
    assert summary["qualified"] is False
