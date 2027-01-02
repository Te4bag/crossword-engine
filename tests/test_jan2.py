"""Budget and reporting conditions for January 2 qualification."""
from itertools import product

import pytest

from crossword import budget, jan2


@pytest.mark.parametrize("history,expected", [
    (10000, (15000, 15000)),
    (9500, (15500, 15000)),
    (8500, (16000, 15500)),
    (5869, (16000, 16000)),
])
def test_only_unspent_history_can_extend_build_reservations(history, expected):
    caps = jan2.limits([dict(phase="history", total_tokens=history)])
    assert (caps["fresh1"][1], caps["fresh2"][1]) == expected
    assert caps["fresh1"][0] == caps["fresh2"][0] == 8
    assert sum(expected) + history <= 40000


def test_stop_before_using_any_of_the_last_eighty_requests():
    counters = dict(rpd=100, tpm=8000, requests_left=80)
    with pytest.raises(budget.Stop, match="Training request reserve reached"):
        jan2.check_balance([dict(limits=counters)])
    jan2.check_balance([dict(limits=dict(counters, requests_left=81))])


def test_unknown_counters_or_pending_attempt_block_the_next_request():
    with pytest.raises(budget.Stop, match="Missing or changed"):
        jan2.check_balance([dict(limits={})])
    with pytest.raises(budget.Stop, match="failed or pending"):
        jan2.check_balance([dict(error="pending")])


def test_a_hole_means_zero_assignments_and_no_score_prediction():
    keys = [str(i) for i in range(8)]
    choices = {k:{"direct":"Only clue"} for k in keys}
    choices["3"] = {}
    choices["4"]["indirect"] = "Second clue"
    rows = {k:dict(answer="entry"+k) for k in keys}
    result = jan2.difficulty(dict(choices=choices, rows=rows), [], 16122026)
    assert result["summary"] == dict(adjustable=["entry4"], holes=["entry3"], assignments=0, fixed=6)
    assert result["ranks"] == []


def test_two_adjustable_entries_have_28_subsets_and_64_fixed_backgrounds():
    scores = {"".join(s):s.count("D") for s in product("DI", repeat=8)}
    assert jan2.conditional_ranges(scores, 2) == dict(
        groups=28*64, minimum=2, mean=2, median=2, maximum=2, zero=0)
    assert jan2.conditional_ranges(scores, 8)["mean"] == 8


def test_range_comparison_rejects_an_incomplete_assignment_table():
    with pytest.raises(ValueError, match="entire eight-entry"):
        jan2.conditional_ranges({"DDDDDDDD":5}, 2)
