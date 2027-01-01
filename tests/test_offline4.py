"""Focused, cache-free checks for the offline Batch 4 diagnostics."""
from datetime import timedelta
from types import SimpleNamespace

import pytest

from crossword import mask_audit as masks
from crossword import ranking_audit as ranks


def story(body, headline="Ravi leads the Hawks in Bristol"):
    return SimpleNamespace(body=body, source=SimpleNamespace(title=headline, published_date=masks.DEV_DAY))


def test_first_mask_is_verbatim_and_bound_to_exact_source_offsets():
    article = story("Ravi led the Hawks to victory in Bristol. Ravi also scored twice in Cardiff.")
    result = masks.propose(article,"Ravi",masks.index_contexts([article]))
    assert result["sentence"] == 1
    assert result["clue"] == "____ led the Hawks to victory in Bristol."
    assert article.body[result["start"]:result["end"]] == result["clue"].replace("____", "Ravi")


@pytest.mark.parametrize("body,reason", [
    ("Ravi and Ravi went to the Bristol final.", "multiple_occurrences"),
    ("Ravi met a Ravioli maker in Bristol on Saturday.", "answer_leak"),
    ("Ravi met Tara via a Bristol club on Saturday.", "answer_leak"),
    ("He met Ravi before the Bristol final in June.", "context"),
    ("Ravi won in Bristol.", "readability"),
    ("Ravi-Jones won the open championship in Bristol in 2008.", "partial_token"),
])
def test_unsafe_masks_abstain_with_explicit_reason(body,reason):
    article = story(body)
    result = masks.propose(article,"RAVI",masks.index_contexts([article]))
    assert result["clue"] is None
    assert result["checked"] == {reason:1}


def test_competing_completion_elsewhere_in_corpus_blocks_mask():
    a = story("Ravi led the Hawks to victory in Bristol.")
    b = story("Mira led the Hawks to victory in Cardiff.")
    result = masks.propose(a,"RAVI",masks.index_contexts([a,b]))
    assert result["checked"] == {"competing_fill":1}


def test_headline_requires_same_neighbor_on_same_side():
    a = story("The Bristol team signed Ravi Kumar on Monday.", "Ravi Kumar joins the team")
    mask = dict(answer="RAVI",**masks.propose(a,"RAVI",masks.index_contexts([a])))
    assert masks.headline_check(a,mask)
    assert not masks.headline_check(story(a.body,"Kumar and Ravi join Bristol"),mask)


def test_other_dates_never_enter_the_competitor_index():
    a = story("Test report.")
    a.source.published_date += timedelta(days=1)
    with pytest.raises(ValueError,match="development day"):
        masks.index_contexts([a])


def test_spearman_treats_equal_penalties_as_ties_and_constant_predictions_as_undefined():
    assert ranks.ranks([3,1,1,2]) == [4,1.5,1.5,3]
    alignment = ranks.alignment([0,0,1,1],[1,1,0,0])
    assert alignment["spearman"] == pytest.approx(-1)
    assert alignment["top_ties"] == 2
    assert ranks.alignment([1,1],[0,1])["spearman"] is None


def test_fixed_states_use_expected_distance_instead_of_distance_of_expected_score():
    mass = ranks.fixed_pmf([1.]*5 + [.5,.5,0.])
    result = ranks.describe(mass)
    assert result == dict(expected_score=6.,distance=.25,hit=.75)


def test_observed_objective_prioritizes_worst_reader():
    first = dict(worst=.7,mean=.65,hit=.4)
    second = dict(worst=.8,mean=.4,hit=.5)
    assert ranks.obj(first) < ranks.obj(second)
