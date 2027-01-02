"""Synthetic, offline checks for the evidence-first development experiment."""
from datetime import date, datetime, timezone

import pytest

from crossword import evidence_archive, evidence_pool, evidence_report, learning
from crossword.contracts import Article, Source
from crossword.storage import fingerprint


def article(city="Dover"):
    source = Source(title=f"{city} Festival opens new venue near Cardiff",
                    published_date=date(2001, 1, 1), url=f"https://example.org/{city}")
    return Article(source=source, published_at=datetime(2001, 1, 1, tzinfo=timezone.utc),
                   topic="entertainment",
                   body=f"The {city} Festival opens a new venue near Cardiff in March.")


def test_body_and_headline_reconstruct_the_original_with_exact_word_and_case():
    a = article()
    catalog, _ = evidence_pool.candidates([a])
    masks = catalog[evidence_pool.identity(str(a.source.url), "DOVER")]["masks"]
    assert {m["clue"].replace("____", m["fill"]) for m in masks} == {a.body, a.source.title}
    for m in masks:
        assert a.body[m["start"]:m["end"]] == a.body
        assert "dover" not in m["clue"].lower()


def test_two_same_length_rivals_prevent_a_unique_festival_fill():
    catalog, _ = evidence_pool.candidates([article("Dover"), article("Leeds")])
    assert not {"DOVER", "LEEDS"} & {r["answer"] for r in catalog.values()}


def test_personal_pronoun_blocks_dependent_body_mask():
    a = article().model_copy(update={"body":"She opened the Dover Festival near Cardiff in March."})
    catalog, _ = evidence_pool.candidates([a])
    assert all(m["anchor"] == "headline_blank" for r in catalog.values() for m in r["masks"])


def test_unsupported_sibling_does_not_remove_grounded_variant(monkeypatch):
    a = article()
    good = "The ____ Festival opens a new venue near Cardiff in March."
    bad = "The ____ Festival opens a new venue near Cardiff in 2029."
    rows = [("example", str(a.source.url), "DOVER", style, clue)
            for style, clue in (("direct", bad), ("indirect", good))]
    monkeypatch.setattr(evidence_archive, "inventory", lambda _: (rows, {}))
    additions, ledger = evidence_archive.screen([a])
    assert [r["status"] for r in ledger["variants"]] == ["no_independent_support", "supported"]
    assert [v["clue"] for group in additions.values() for v in group] == [good]


def test_unsupported_actor_role_is_rejected():
    a = article().model_copy(update={"body":"Marin plays Violet in the Dover Festival production."})
    clue = "Actor played by Marin in the Dover Festival production"
    assert evidence_archive.support_for("VIOLET", clue, a) is None


def test_optional_clue_exposing_another_answer_is_never_offered():
    layout = {"rows":{
        "1A":dict(ref="a", answer="DOVER", mask={"clue":"____ Festival opens"}),
        "2D":dict(ref="b", answer="CARDIFF", mask={"clue":"Concert venue in ____"})}}
    additions = {"a":[dict(style="indirect", clue="Festival near Cardiff")]}
    assert evidence_report.offer(layout, additions)["1A"] == {"direct":"____ Festival opens"}


def test_scoring_rejects_changed_pool_or_reading_pack():
    a = article()
    plan = dict(layouts=[], pool=fingerprint([]), corpus=fingerprint([a.model_dump(mode="json")]))
    with pytest.raises(ValueError, match="Changed shared pool"):
        evidence_report.score(dict(plan, layouts=[{}]), [a], learning.prior())
    with pytest.raises(ValueError, match="Changed reading pack"):
        evidence_report.score(plan, [article("Leeds")], learning.prior())
