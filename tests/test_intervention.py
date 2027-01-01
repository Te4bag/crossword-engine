"""Offline Batch 3b checks. No provider credentials, private snapshots or run logs."""
import json
from collections import Counter
from datetime import date, datetime, timezone

import pytest

from crossword import game, intervention, qualification, reviewer
from crossword.contracts import Article, PlayerView, Source, reading_pack
from crossword.qualification_report import read


@pytest.fixture
def article():
    return Article(source=Source(title="Cup match", url="https://example.org/match",
                                 published_date=date(2026, 12, 16)),
                   topic="sports", published_at=datetime(2026, 12, 16, tzinfo=timezone.utc),
                   body="India won the cup.\n\nThe trophy was awarded in May.")


@pytest.fixture
def pair():
    return dict(answer="CUP", direct="Prize won by India", indirect="Trophy awarded in May",
                evidence="India won the cup.", review="SENSITIVE DECISION", accepted=True)


def test_new_prompt_omits_only_explicit_persona_and_keeps_reading_policy(article):
    state = PlayerView(persona="entertainment_fan", topic="sports", clue="Prize",
                       pattern="_U_", news=reading_pack((article,), "entertainment_fan", "permitted"))
    labelled = game.player_messages(state, article.source.published_date)
    unlabelled = game.unlabelled_player_messages(state, article.source.published_date)
    expected = json.loads(labelled[1]["content"])
    assert expected.pop("persona") == "entertainment_fan"
    assert expected["news"] == [{"headline": "Cup match"}]
    assert unlabelled[0] == labelled[0]
    assert json.loads(unlabelled[1]["content"]) == expected
    assert state.persona == "entertainment_fan"


def test_only_shared_clue_assignments_count_toward_joint_score_range():
    rows = [dict(word="1A", persona="A", direct_correct=True, indirect_correct=False),
            dict(word="1A", persona="B", direct_correct=False, indirect_correct=True)]
    combos = intervention.assignments(rows)
    assert {(c["A"], c["B"]) for c in combos} == {(1, 0), (0, 1)}
    rows[0]["direct_correct"] = None
    assert intervention.assignments(rows) == []


def test_prompt_excludes_answer_key_prior_decision_and_supporting_quote_field(article, pair):
    prompt, _ = reviewer.prepare([(article, [pair])], seed=1, evidence=True)
    story = json.loads(prompt[1]["content"])[0]
    assert set(story) == {"title", "paragraphs", "items"}
    assert story["items"] == [["1", 3, pair["direct"], pair["indirect"]]]
    assert "SENSITIVE DECISION" not in str(prompt)


def test_batching_preserves_whole_stories_within_limits(article, pair):
    groups = [(article, [pair] * 3) for _ in range(7)]
    packed = reviewer.batches(groups)
    assert [sum(len(ps) for _, ps in batch) for batch in packed] == [9, 9, 3]
    with pytest.raises(ValueError, match="batch size"):
        reviewer.batches([(article, [pair] * 10)])


def verdict(**changes):
    item = dict(id="1", direct="CUP", indirect="CUP", left=1, right=2, code="common",
                quote1="won the cup", quote2="awarded in May", critique="Winner and date")
    return {**item, **changes}


@pytest.mark.parametrize("changes,expected", [
    ({}, "common"), ({"indirect": "HAT"}, "solution_mismatch"),
    ({"left": 8}, "missing_support"), ({"quote2": "awarded yesterday"}, "unverified_quote"),
    ({"code": "role"}, "role"), ({"critique": ""}, "missing_distinction")])
def test_review_acceptance_requires_matching_solutions_and_evidence(article, pair, changes, expected):
    _, lookup = reviewer.prepare([(article, [pair])], seed=1, evidence=True)
    text = json.dumps({"verdicts": [verdict(**changes)]})
    result, = reviewer.adjudicate(text, lookup, evidence=True)
    assert result["decision"] == expected
    assert result["accepted"] == (expected == "common")


def test_missing_or_duplicate_reviews_stop_without_becoming_rejections(article, pair):
    _, lookup = reviewer.prepare([(article, [pair])], seed=1)
    for values in ([], [verdict(), verdict()]):
        with pytest.raises(ValueError, match="verdict IDs|verdict ID"):
            reviewer.adjudicate(json.dumps({"verdicts": values}), lookup, evidence=True)


def test_preflight_rejects_excess_requests_or_tokens():
    with pytest.raises(ValueError, match="quota"):
        qualification.capacity([], 101, 1)
    with pytest.raises(ValueError, match="quota"):
        qualification.capacity([{"total_tokens": 199999}], 1, 2)


def test_published_intervention_keeps_original_guesses_and_balanced_splits():
    attempts = {(r["persona"], r["turn"]): r for r in read("../b3/attempts.csv")}
    rows = read("matched.csv")
    assert len(rows) == len(attempts) == 24
    for row in rows:
        prior = attempts.pop((row["persona"], row["turn"]))
        for field in ("pattern", "answer", "word", "topic", "style", "headline_hits", "permitted_body_hits"):
            assert row[field] == prior[field]
        for suffix in ("id", "guess", "correct"):
            assert row[row["style"] + "_" + suffix] == prior["A_" + suffix]
    assignments = read("assignments.csv")
    assert len(assignments) == 256
    assert sum(c["direct_count"] == "4" for c in assignments) == 70
    assert Counter(c["balanced"] for c in assignments) == {"True": 24, "False": 232}
    assert sum(c["in_target"] == "3" for c in assignments) == 128


def test_published_reviewer_coverage_preserves_failures_and_false_accepts():
    first, second = read("review.csv"), read("evidence.csv")
    assert len(first) == len(second) == 37
    assert {(r["review_id"], r["answer"]) for r in first} == {
        (r["review_id"], r["answer"]) for r in second}
    assert Counter(r["result"] for r in first) == {
        "false_accept": 18, "false_reject": 3, "true_accept": 7, "true_reject": 9}
    assert Counter(r["result"] for r in second) == {"false_reject": 10, "true_reject": 27}
    assert Counter(r["status"] for r in read("generation.csv")) == {"unavailable": 8, "unrequested": 2}
