"""Offline recovery contracts, using only invented clues and articles."""
from types import SimpleNamespace

import pytest

from crossword import grid, local_pool, repair41
from crossword.budget import Stop
from crossword.clue_review import classify, judge
from crossword.learning_report import fixture
from crossword.normalization import normalize
from crossword.recovery_report import gates


def test_normalization_changes_case_only():
    assert normalize("WiCkEt") == "WICKET"
    for word in ("a", "tenletters", "A B", "A-B", "Café", " Test", "A9C", None):
        with pytest.raises(ValueError):
            normalize(word)


def test_grounding_and_uniqueness_are_separate_and_empty_rival_is_unavailable():
    article = SimpleNamespace(body="John Paul won the race in Durban.")
    verdict = dict(support="grounded", rival="Paul", exclusion="given name", unique=True)
    good = classify(verdict, article, "JOHN", "Given name of the winner in Durban")
    assert good["status"] == "pass"
    vague = classify(verdict, article, "JOHN", "Winner in Durban")
    assert (vague["grounded"], vague["discriminating"]) == (True, False)
    outside = classify(dict(verdict, support="outside"), article, "JOHN",
                       "Given name of the veteran winner in Durban")
    assert (outside["grounded"], outside["discriminating"]) == (False, True)
    malformed = classify(dict(verdict, rival=""), article, "JOHN", "Winner in Durban")
    assert malformed == {"status": "malformed"}


def test_provider_failure_is_never_a_semantic_rejection():
    def fail(*args):
        raise Stop("infrastructure", "provider timeout")
    article = SimpleNamespace(body="Ate rice.", source=SimpleNamespace(url="https://example.org"))
    result = judge(SimpleNamespace(ask=fail), [("a", article, "RICE", "Food")])
    assert result["a"]["status"] == "infrastructure"


def test_repair_requests_only_failed_style_and_keeps_the_original():
    option = SimpleNamespace(answer="MEDAL", evidence=["Mira received a medal."])
    def respond(kind, request):
        assert kind == "repair"
        return {"1A": {"indirect": "Award presented to Mira"}}
    old = dict(text="Mira's medal", status="structural")
    first = dict(text="Prize for Mira", status="pass")
    row = dict(variants=dict(direct=first, indirect=old), original={})
    repair41.generate(SimpleNamespace(ask=respond), {"1A": (option, ["indirect"], None)},
                      {"1A": row}, repair=True)
    assert row["original"] == {"indirect": old}
    assert row["variants"]["direct"] == first
    assert row["variants"]["indirect"]["status"] == "pending"
    assert repair41.retained(row) == {"direct": first["text"]}


def test_fallback_requires_distinct_facts_and_preserves_two_entries_per_topic():
    _, _, articles, _, _ = fixture(1)
    pool = [local_pool.Option(a, a.body.split()[3], "common" if i else "name", (1,), 1)
            for i, a in enumerate(articles)]
    assert len({p.entry.story for p in local_pool.arrange(pool, 42)}) == 8
    shared = articles[2].model_copy(update={"body": "Mira released an album. Lee announced a merger."})
    pool[2] = local_pool.Option(shared, "ALBUM", "common", (1,), 1)
    pool[5] = local_pool.Option(shared, "MERGER", "common", (2,), 1)
    with pytest.raises(ValueError):
        grid.arrange(pool, 42)
    chosen = local_pool.arrange(pool, 42)
    assert len({p.entry.story for p in chosen}) == 7
    assert len({p.entry.answer for p in chosen}) == 8
    assert all(sum(p.entry.article.topic == topic for p in chosen) >= 2 for topic in grid.TOPICS)
    pool[5] = local_pool.Option(shared, "MERGER", "common", (1,), 1)
    with pytest.raises(ValueError):
        local_pool.arrange(pool, 42)


def test_fixed_wording_never_substitutes_for_an_audited_pair_at_qualification():
    cost = dict(calls=8, budgeted_tokens=14000)
    build = dict(automated=dict(stories=8), audited_adjustable=8, cost=cost)
    historical = dict(current=dict(true_accept=8, true_reject=27, false_reject=2), cost=cost)
    report = dict(history=historical, fresh1=build, fresh2=build.copy())
    assert all(gates(report).values())
    report["fresh2"]["audited_adjustable"] = 7
    assert not gates(report)["eight_audited_pairs_each"]
    historical["current"] = dict(true_accept=8, true_reject=27, unavailable=2)
    assert not gates(report)["complete_history"]
    cost["budgeted_tokens"] = 32001
    assert not gates(report)["within_caps"]
