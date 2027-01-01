"""Exact one-pass gameplay, shared-clue selection and auditable round updates."""
import random
from fractions import Fraction
from functools import cache, lru_cache
from itertools import product
from statistics import fmean

from . import game, learning


def distance(score):
    return max(5 - score, 0, score - 6)


def objective(readers):
    distances = [r["distance"] for r in readers.values()]
    return max(distances), fmean(distances), -fmean(r["hit"] for r in readers.values())


@lru_cache(maxsize=48)
def _tree(geometry, persona, seed, limit):
    """Paths depend on board, order, streak and topic, independently of model weights."""
    count = len(geometry)
    order = list(range(count))  # caller sorted by word ID, as in game.play
    random.Random(seed).shuffle(order)
    nodes = []

    def add(remaining, visible, solved, misses):
        if not remaining or misses >= limit:
            pmf = tuple(float(k == solved) for k in range(count + 1))
            result = (pmf + (float(misses >= limit), float(count - len(remaining))),)
        else:
            def priority(i):
                cells, topic = geometry[i]
                return Fraction(len(visible & cells), len(cells)), persona == topic + "_fan"

            i = max(remaining, key=priority)
            rest = [j for j in remaining if j != i]
            mask = sum(1 << j for j in rest)
            hit = add(rest, visible | geometry[i][0], solved + 1, 0)
            miss = add(rest, visible, solved, misses + 1)
            result = (i, float(priority(i)[0]), mask, hit, miss)
        nodes.append(result)
        return len(nodes) - 1

    root = add(order, frozenset(), 0, 0)
    return nodes, root


def _reader(words, articles, persona, weights, seed):
    geometry = tuple((frozenset(game.cells(w)), w.topic) for w in words)
    nodes, root = _tree(geometry, persona, seed, game.LIMITS[persona])
    access = [learning.access(w, articles, persona) for w in words]

    @cache
    def probability(i, fraction, direct):
        return learning.predict(weights, dict(**access[i], fraction=fraction, direct=direct))

    @cache
    def visit(node, mask):
        state = nodes[node]
        if len(state) == 1:
            return state[0]
        i, fraction, rest, hit, miss = state
        p = probability(i, fraction, bool(mask & (1 << i)))
        # Styles of attempted entries no longer affect this subtree.
        left = visit(hit, mask & rest)
        right = visit(miss, mask & rest)
        return tuple(p * a + (1 - p) * b for a, b in zip(left, right))

    def evaluate(mask):
        *scores, give_up, attempts = visit(root, mask)
        return dict(scores=tuple(scores), give_up=give_up, attempts=attempts,
                    expected_score=sum(k * p for k, p in enumerate(scores)),
                    distance=sum(distance(k) * p for k, p in enumerate(scores)),
                    hit=sum(scores[5:7]))

    return evaluate


def rank(words, articles, variants, weights, seed):
    """Rank all shared assignments. A single available style makes an entry fixed."""
    words = sorted(words, key=lambda w: w.id)
    ids = [w.id for w in words]
    if len(set(ids)) != len(words) or not 1 <= len(words) <= 8 or set(variants) != set(ids):
        raise ValueError("Expected distinct words and matching clue options")
    for options in variants.values():
        if not options or set(options) - {"direct", "indirect"} or any(
            not isinstance(clue, str) or not clue.strip() for clue in options.values()
        ):
            raise ValueError("Supply one or two named, nonempty clue options per word")
    evaluators = {p: _reader(words, articles, p, weights, seed) for p in game.LIMITS}
    results = []
    for styles in product(*(sorted(variants[k]) for k in ids)):
        mask = sum(1 << i for i, s in enumerate(styles) if s == "direct")
        readers = {p: evaluate(mask) for p, evaluate in evaluators.items()}
        results.append(dict(styles=dict(zip(ids, styles)), readers=readers, objective=objective(readers)))
    random.Random(seed).shuffle(results)
    # Treat floating point noise in symmetric boards as a tie.
    return sorted(results, key=lambda r: tuple(round(v, 12) for v in r["objective"]))


def compare(words, articles, variants, weights, frozen, previous, seed):
    """Assess frozen and previous choices with the same current predictor and grid."""
    current = rank(words, articles, variants, weights, seed)
    selected = current[0]
    by_styles = {tuple(r["styles"].items()): r for r in current}
    comparisons = {}
    for name, reference in (("frozen", frozen), ("previous", previous)):
        if reference == weights:
            original = selected
        else:
            original = rank(words, articles, variants, reference, seed)[0]
        counterfactual = by_styles[tuple(original["styles"].items())]
        changed = [k for k in selected["styles"] if selected["styles"][k] != original["styles"][k]]
        gain = [round(a - b, 12) for a, b in zip(counterfactual["objective"], selected["objective"])]
        reason = next((metric for metric, delta in zip(("worst_distance", "mean_distance", "mean_hit"), gain)
                       if delta), "seeded_tie" if changed else "same_assignment")
        comparisons[name] = dict(changed=changed, under_own_model=original,
                                 under_current_model=counterfactual,
                                 predicted_gain=dict(zip(("worst_distance", "mean_distance", "mean_hit"), gain)),
                                 improved=reason not in ("seeded_tie", "same_assignment"), reason=reason)
    return dict(assignments=len(current), adjustable=sum(len(v) == 2 for v in variants.values()),
                selected=selected, **comparisons)
