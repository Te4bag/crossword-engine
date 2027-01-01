"""Synthetic-only checks of optimizer, regularization, referee parity and round persistence."""
import itertools
import json
import math
from collections import Counter

import pytest

from crossword import game, learning, optimizer, rounds
from crossword.contracts import Puzzle
from crossword.learning_report import SEED, fixture, simulate
from crossword.news import DEV_DAY


def test_intercept_and_access_multipliers_match_both_models():
    for model in learning.MODELS:
        weights = learning.prior(model)
        blank = dict(available=False, in_topic=False, headline_visible=False, direct=False, fraction=0)
        assert learning.predict(weights, blank) == .5
        exposed = dict(blank, available=True, in_topic=True, headline_visible=True)
        assert learning.predict(weights, exposed) == pytest.approx(2/3)
        assert learning.predict(weights, dict(exposed, direct=True)) == pytest.approx(2.5/3.5)
        assert learning.predict(weights, dict(exposed, fraction=1)) == pytest.approx(.8)


def test_regularization_handles_separation_and_empty_data_without_moving_frozen_weights():
    center = learning.prior()
    assert learning.fit([], center) == center
    rows = [dict(available=True, direct=False, fraction=0., correct=True)] * 30
    weak = learning.fit(rows, center, .25)
    strong = learning.fit(rows, center, 4)
    assert center == learning.prior()
    assert 0 < strong["intercept"] < weak["intercept"] < 20
    assert strong["direct"] == weak["direct"] == center["direct"]
    assert learning.losses(weak, rows)["log_loss"] < learning.losses(strong,rows)["log_loss"]


def test_missing_score_is_not_a_miss():
    with pytest.raises(ValueError, match="Only scored"):
        learning.fit([dict(available=True, direct=True, fraction=.25, correct=None)], learning.prior())
    with pytest.raises(ValueError, match="Regularization"):
        learning.fit([], learning.prior(), 0)


def test_accessible_and_private_overlap_exclude_the_answer():
    _, words, articles, variants, evidence = fixture(1)
    w = words[0]
    other = next(p for p in game.LIMITS if p != w.topic + "_fan")
    articles = tuple(a.model_copy(update={"body":a.body + " Quartz."}) if a.source == w.source
                     else a for a in articles)
    def inspect(persona):
        return learning.features(w,articles,persona,"indirect",w.answer + " quartz",0,
                                 evidence[w.id] + " Quartz.")
    private = inspect(other)
    owner = inspect(w.topic + "_fan")
    assert private["passage_overlap"] is None and private["creator_only_overlap"] == 1
    assert owner["passage_overlap"] == 1 and owner["creator_only_overlap"] is None
    assert not private["evidence_accessible"] and owner["evidence_accessible"]
    shared = learning.features(w,articles,other,"indirect","event",0,evidence[w.id]+" Quartz.")
    assert shared["creator_only_overlap"] == 0  # Other permitted stories also say "event".
    assert "visible_overlap" not in learning.prior()


def test_fixed_wording_limits_assignment_count_and_keeps_probability_mass():
    _, words, articles, variants, _ = fixture(1)
    for w in words[:5]:
        del variants[w.id]["direct"]
    ranked = optimizer.rank(words, articles, variants, learning.prior(), SEED)
    assert len(ranked) == 8
    assert [r["objective"] for r in ranked] == sorted(r["objective"] for r in ranked)
    for row in ranked:
        assert all(row["styles"][w.id] == "indirect" for w in words[:5])
        for reader in row["readers"].values():
            assert sum(reader["scores"]) == pytest.approx(1)
            assert reader["hit"] == pytest.approx(sum(reader["scores"][5:7]))
            assert reader["distance"] == pytest.approx(sum(
                optimizer.distance(i)*p for i,p in enumerate(reader["scores"])))


@pytest.mark.parametrize("intercept,score", [(-1000.,0), (1000.,8)])
def test_deterministic_extremes_respect_each_stopping_limit(intercept, score):
    _, words, articles, variants, _ = fixture(1)
    fixed = {k:dict(direct=v["direct"]) for k,v in variants.items()}
    weights = dict(learning.prior(),intercept=intercept)
    readers = optimizer.rank(words,articles,fixed,weights,SEED)[0]["readers"]
    for persona,r in readers.items():
        assert r["scores"][score] == 1
        assert r["attempts"] == (8 if score else game.LIMITS[persona])
        assert r["give_up"] == (not score)


def test_exact_enumeration_matches_every_referee_path_with_crossings():
    _, words, articles, variants, _ = fixture(2)
    fixed = {k:dict(direct=v["direct"]) for k,v in variants.items()}
    weights = learning.prior()
    ranked = optimizer.rank(words,articles,fixed,weights,SEED)
    by_clue = {w.clue:w for w in words}
    for persona in game.LIMITS:
        actual = ranked[0]["readers"][persona]
        mass = Counter()
        for outcomes in itertools.product((False,True), repeat=8):
            path = iter(outcomes)
            factors = []
            def guess(view):
                word = by_clue[view.clue]
                x = learning.access(word,articles,persona)
                p = learning.predict(weights,dict(**x,direct=True,
                    fraction=1-view.pattern.count("_")/len(view.pattern)))
                correct = next(path)
                factors.append(p if correct else 1-p)
                return word.answer if correct else ""
            play, _ = game.play(words, articles, persona, SEED, guess)
            mass[play.words_solved] += math.prod(factors) / (2**(8-len(factors)))
        assert actual["scores"] == pytest.approx([mass[k] for k in range(9)])


def test_objective_prioritizes_worst_reader_before_mean_and_hit_rate():
    a = dict(x=dict(distance=.7, hit=.8), y=dict(distance=.7, hit=.7))
    b = dict(x=dict(distance=.8, hit=.9), y=dict(distance=.1, hit=.9))
    assert optimizer.objective(a) < optimizer.objective(b)


def test_journal_resumes_identically_and_counts_only_real_attempts(tmp_path):
    path = tmp_path / "synthetic.json"
    board, words, articles, variants, evidence = fixture(1)
    cfg = dict(seed=SEED,scope="synthetic")
    choice = rounds.plan(path, words, articles, variants, evidence, **cfg)
    assert rounds.plan(path, words, articles, variants, evidence, **cfg) == choice
    assert choice["comparison"]["frozen"]["changed"] == []
    assert choice["wording"] == variants
    styles = choice["comparison"]["selected"]["styles"]
    selected = tuple(w.model_copy(update={"clue":variants[w.id][styles[w.id]]}) for w in words)
    plays = [game.play(selected,articles,p,SEED,lambda v:"")[0] for p in game.LIMITS]
    puzzle = Puzzle(puzzle_id="dry", news_date=words[0].source.published_date,
                    grid=board, words=selected, plays=plays)
    entry = rounds.complete(path,puzzle,articles,variants,evidence,**cfg)
    assert entry["cumulative_attempts"] == 13
    assert len(entry["attempted"]) == sum(game.LIMITS.values())
    assert rounds.complete(path,puzzle,articles,variants,evidence,**cfg) == entry
    assert len(json.loads(path.read_bytes())["rounds"]) == 1
    assert json.loads(path.read_bytes())["config"]["centers"]["availability"] == learning.prior()
    with pytest.raises(ValueError,match="chronological"):
        rounds.plan(path,words,articles,variants,evidence,**cfg)
    with pytest.raises(ValueError,match="configuration"):
        rounds.plan(path,words,articles,variants,evidence,**dict(cfg,seed=1))


def test_development_and_wrong_scope_are_excluded():
    with pytest.raises(ValueError,match="Development"):
        rounds._validate_scope(DEV_DAY, [], "training")
    with pytest.raises(ValueError,match="Development"):
        rounds.config(1,"development",1)


def test_later_decision_compares_both_assignments_using_latest_weights(tmp_path):
    path = tmp_path / "journal.json"
    first = simulate(path,1)
    second = simulate(path,2)
    assert second["before"] == first["after"]
    result = second["comparison"]
    assert result["previous"] == result["frozen"]
    assert result["previous"]["changed"]
    assert result["previous"]["improved"]
    assert result["selected"]["objective"] < result["previous"]["under_current_model"]["objective"]
