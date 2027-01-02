"""An approving judge or a sibling's context cannot make a variant stand alone."""
import pytest

from crossword import masking, safeguards
from crossword.learning_report import fixture


@pytest.mark.parametrize("clue, evidence", [
    ("Athlete who won gold in the final", "Linden won gold in the final at Brighton."),
    ("Striker who scored 4 goals in the match", "Linden scored 4 goals against Oxford."),
    ("Singer who earned 2 million on Friday", "Linden earned 2 million in Bath on Friday."),
    ("Minister who signed the agreement", "Linden signed the agreement in York."),
    ("Winner with 96 points in May", "Linden was the winner with 96 points in May."),
    ("Team that finished first in Oslo", "Linden finished first in Bergen."),
])
def test_generic_or_uncited_event_context_fails_even_with_a_positive_verdict(clue, evidence):
    decision = safeguards.assess("LINDEN", clue, evidence, {"status": "pass", "rival": "NONE"})
    assert decision["status"] == "reject"
    assert "insufficient_event_context" in decision["reasons"]


@pytest.mark.parametrize("clue, evidence", [
    ("Striker who scored 4 goals against Oxford", "Linden scored 4 goals against Oxford."),
    ("Minister who approved coastal flood barriers", "Linden approved coastal flood barriers."),
    ("Winner with 96 points at the Brighton meet", "Linden won with 96 points at Brighton."),
])
def test_cited_identifying_details_survive_the_context_check(clue, evidence):
    decision = safeguards.assess("LINDEN", clue, evidence, {"status": "pass"})
    assert decision["status"] == "pass", decision["reasons"]


def test_reviewer_exclusion_cannot_lend_a_missing_venue_to_a_clue():
    source = "Linden won the championship in York with 24 points."
    verdict = dict(status="pass", rival="NONE", exclusion="Champion in York")
    decision = safeguards.assess("LINDEN", "Winner with 24 points", source, verdict)
    assert "insufficient_event_context" in decision["reasons"]
    unavailable = safeguards.assess("LINDEN", "Winner with 24 points", source, {"status":"malformed"})
    assert unavailable["status"] == "unavailable"


def test_statistic_only_source_mask_still_needs_event_context():
    article = fixture(1)[2][0]
    sentence = "Linden scored 3 goals and won the match by 2 points."
    source = article.source.model_copy(update={"title": "Linden scored 3 goals"})
    article = article.model_copy(update={"source": source, "body": sentence})
    index = masking.index_contexts([article], day=source.published_date)
    proposal = safeguards.fallback(article, "LINDEN", index, [])
    assert proposal["status"] == "insufficient_event_context"
