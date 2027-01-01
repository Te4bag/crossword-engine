"""Offline safeguards must work even with an overconfident upstream reviewer."""
from copy import deepcopy

import pytest

from crossword import safeguards
from crossword.guard_report import allowance
from crossword.learning_report import fixture
from crossword.local_pool import Option


@pytest.mark.parametrize("answer,clue,source,reason", [
    ("PARK", "Actor portraying the hero in Bristol", "Jo Lee plays Park Jones in Bristol.", "performer_role_swap"),
    ("FORD", "Bristol champion", "John Ford won in Bristol.", "ambiguous_name_part"),
    ("JOHN", "Surname of the Bristol champion", "John Ford won in Bristol.", "wrong_name_position"),
    ("LAND", "Region winning in Bristol", "North Land won in Bristol.", "part_for_whole"),
    ("DUNES", "The team from Dune that won", "The Dunes won the match.", "singular_leak"),
    ("RAVI", "Tara visited Bristol", "Ravi visited Bristol.", "answer_leak"),
    ("GOALS", "The margin of 7 in Bristol", "The team won by 7 goals in Bristol.", "quantity_for_unit"),
    ("NOVAK", "Daughter racing in Wales", "Novak raced in Wales.", "unsupported_relationship"),
    ("NOVAK", "Winner at Lake Forest", "Novak won at Lake City.", "unsupported_name"),
    ("NOVAK", "Scored 78 in Wales", "Novak scored 19 in Wales.", "unsupported_number"),
    ("NOVAK", "Will be at the Wales race", "Novak may be at the Wales race.", "increased_certainty"),
    ("NOVAK", "He ran in Wales", "Novak ran in Wales.", "unresolved_reference"),
])
def test_approval_cannot_override_a_known_defect(answer, clue, source, reason):
    decision = safeguards.assess(answer, clue, source, {"status":"pass"})
    assert decision["status"] == "reject"
    assert reason in decision["reasons"]


def test_reviewer_cannot_use_a_number_from_the_other_clue():
    verdict = dict(status="pass", rival="Cole", exclusion="Winner with 95 points")
    source = "Ford won in York with 95 points."
    decision = safeguards.assess("FORD", "Winner in York", source, verdict)
    assert "borrowed_number" in decision["reasons"]


def reviewed_layout():
    _, _, articles, _, _ = fixture(1)
    corpus, options, rows = [], {}, {}
    for i, a in enumerate(articles):
        key = str(i)
        name = a.body.split()[3]
        source = a.source.model_copy(update={"title": f"Bristol {name} opened in Wales"})
        body = f"Bristol {name} opened {i+2} venues in Wales on May 12 to record crowds."
        article = a.model_copy(update={"source":source, "body":body})
        corpus.append(article)
        option = options[key] = Option(article, name, "common", (1,), 0)
        rows[key] = dict(answer=name, topic=article.topic, source=option.story, evidence=[body],
                         ids=[1], original={}, variants={
                             "direct":dict(status="pass", text="Bristol opening on May 12"),
                             "indirect":dict(status="pass", text="The record crowds in Wales")})
    return rows, options, corpus


def test_mask_only_when_no_reliable_variant_remains_and_never_on_an_outage():
    rows, _, corpus = reviewed_layout()
    for key in ("0","1","2"):
        rows[key]["variants"]["direct"]["text"] = "Bristol opening on May 13"
    rows["0"]["variants"]["indirect"]["text"] = "The daughter in Wales"
    rows["2"]["variants"]["indirect"] = dict(status="malformed")
    original = deepcopy(rows)
    result = safeguards.screen_grid(rows,corpus)
    assert rows == original
    assert result["trace"]["0"]["origin"] == "mask"
    assert result["choices"]["0"] == {"direct":"Bristol ____ opened 2 venues in Wales on May 12 to record crowds."}
    assert result["choices"]["1"] == {"indirect":"The record crowds in Wales"}
    assert result["choices"]["2"] == {}
    assert "fallback" not in result["trace"]["2"]
    assert len(result["choices"]["3"]) == 2


def test_approved_clue_exposing_another_answer_is_excluded_from_this_grid():
    rows, _, corpus = reviewed_layout()
    rows["0"]["variants"]["direct"]["text"] = "Bristol opening after the WICKET event"
    result = safeguards.screen_grid(rows,corpus)
    assert "other_answer" in result["trace"]["0"]["variants"]["direct"]["reasons"]
    assert list(result["choices"]["0"]) == ["indirect"]


def test_fallback_cannot_rescan_after_a_headline_mismatch():
    rows, _, corpus = reviewed_layout()
    a = corpus[0]
    corpus[0] = a.model_copy(update={"source":a.source.model_copy(update={"title":"Wales opening"})})
    for v in rows["0"]["variants"].values():
        v["status"] = "reject"
    result = safeguards.screen_grid(rows,corpus)
    assert result["trace"]["0"]["fallback"]["status"] == "no_headline_anchor"
    assert not result["choices"]["0"]


def test_changed_support_and_duplicate_sources_fail_closed():
    rows, _, corpus = reviewed_layout()
    rows["0"]["evidence"] = ["Invented claim."]
    with pytest.raises(ValueError,match="Changed evidence"):
        safeguards.screen_grid(rows,corpus)
    rows["0"]["source"] = rows["1"]["source"]
    with pytest.raises(ValueError,match="distinct stories"):
        safeguards.screen_grid(rows,corpus)


def test_generation_review_and_bounded_repair_share_the_same_safeguards():
    rows, options, corpus = reviewed_layout()
    for row in rows.values():
        row["variants"] = {}

    class FakeClient:
        repairs = []

        def ask(self, kind, request):
            fields = request[1]["json_schema"]["schema"]["properties"]
            if kind == "generate":
                return {k:dict(direct="Bristol opening on May 13",
                               indirect="The record crowds in Wales") for k in fields}
            if kind == "repair":
                self.repairs.append(list(fields))
                assert all(set(v["properties"])=={"direct"} for v in fields.values())
                return {k:dict(direct="Bristol opening on May 12") for k in fields}
            assert kind == "review"
            return {k:dict(support="grounded",rival="NONE",unique=True,
                           exclusion="Wales opening") for k in fields}

    api = FakeClient()
    result = safeguards.build(options,rows,corpus,api)
    assert api.repairs == [["0","1","2"]]
    assert sum(len(x)==2 for x in result["choices"].values()) == 3
    assert all(v["indirect"]=="The record crowds in Wales" for v in result["choices"].values())
    again = safeguards.finish_reviewed(result["rows"],corpus,options,api)
    assert again["repairs"] == []
    assert api.repairs == [["0","1","2"]]


def test_budget_protects_training_and_reserves_for_unbilled_requests():
    def can_spend(phase, records, reserve, calls=100, tokens=200000):
        return allowance(phase, records, reserve, calls_left=calls, tokens_left=tokens)

    assert can_spend("history",[],5000)
    assert not can_spend("history",[],5000,calls=80)
    assert not can_spend("history",[],5000,tokens=164999)
    assert not can_spend("history",[dict(phase="history",reserve=6000)],4001)
    assert not can_spend("fresh1",[dict(phase="fresh1",total_tokens=500)]*8,100)
    spend = [dict(phase="history",total_tokens=5000)]*2
    spend += [dict(phase="fresh1",total_tokens=4000)]*4
    spend += [dict(phase="fresh2",total_tokens=3000)]*4
    assert can_spend("fresh2",spend,2000)
    assert not can_spend("fresh2",spend,2001)
