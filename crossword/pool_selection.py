"""Compare complete crossword choices under different weights on identical inputs."""
from . import game, learning, optimizer
from .storage import fingerprint


def encode(candidate):
    return dict(candidate, words=[w.model_dump(mode="json") for w in candidate["words"]])


def signature(pool, articles):
    return fingerprint([[encode(g) for g in pool], [a.model_dump(mode="json") for a in articles]])


def answer_set(g):
    return sorted(w.answer for w in g["words"])


def identifier(g):
    return fingerprint(answer_set(g))[:16]


def ranges(records):
    out = {}
    for p in game.LIMITS:
        out[p] = {}
        for metric in ("expected_score", "hit", "distance"):
            values = [r["readers"][p][metric] for r in records]
            out[p][metric] = [min(values), max(values)]
    return out


def ranked(pool, articles, weights, seed):
    """Preserve exact within-grid scoring, objective and seeded tie order."""
    actions = []
    for g in pool:
        adjustable = sum(len(v) == 2 for v in g["variants"].values())
        key = identifier(g)
        records = optimizer.rank(g["words"], articles, g["variants"], weights, seed)
        actions.extend(dict(grid_id=key, adjustable=adjustable, **r) for r in records)
    return sorted(actions, key=lambda r:(tuple(round(x, 12) for x in r["objective"]), -r["adjustable"]))


def describe(g, action):
    styles = action["styles"]
    return dict(grid_id=action["grid_id"], answers=answer_set(g),
                clues={w.answer:g["variants"][w.id][styles[w.id]] for w in g["words"]},
                styles={w.answer:styles[w.id] for w in g["words"]},
                origins={w.answer:g.get("origins", {}).get(w.id, {}).get(styles[w.id], {}).get("origin")
                         for w in g["words"]}, objective=action["objective"],
                expected={p:r["expected_score"] for p,r in action["readers"].items()})


def changes(reference, selected):
    before, after = reference["clues"], selected["clues"]
    wording = {answer:dict(before=before[answer], after=after[answer])
               for answer in sorted(before.keys() & after.keys()) if before[answer] != after[answer]}
    return dict(added=sorted(after.keys()-before.keys()), removed=sorted(before.keys()-after.keys()),
                wording=wording, decision_changed=bool(wording or before.keys() != after.keys()))


def compare(pool, articles, current, frozen, previous, seed):
    by_id = {identifier(g):g for g in pool}
    if not pool or len(by_id) != len(pool):
        raise ValueError("Expected distinct answer sets in a nonempty pool")
    actions = ranked(pool, articles, current, seed)
    selected = actions[0]
    chosen = by_id[selected["grid_id"]]
    adaptive = describe(chosen, selected)
    candidates = []
    for key, g in by_id.items():
        group = [a for a in actions if a["grid_id"] == key]
        exposure = {p:[learning.access(w, articles, p) for w in g["words"]] for p in game.LIMITS}
        candidates.append(dict(grid_id=key, answers=answer_set(g), assignments=len(group),
            adjustable=group[0]["adjustable"], ranges=ranges(group), best_objective=group[0]["objective"],
            headline_visible=sum(a["headline_visible"] for a in next(iter(exposure.values()))),
            available={p:sum(a["available"] for a in rows) for p, rows in exposure.items()},
            sources=len({str(w.source.url) for w in g["words"]})))
    result = dict(selected=selected, adjustable=selected["adjustable"], assignments=2**selected["adjustable"],
                  pool_assignments=len(actions), candidates=candidates, adaptive=adaptive,
                  ranges=ranges(actions))
    best = {fingerprint(current):selected}
    for name, weights in (("frozen", frozen), ("previous", previous)):
        key = fingerprint(weights)
        if key not in best:
            best[key] = ranked(pool, articles, weights, seed)[0]
        original = best[key]
        reference = describe(by_id[original["grid_id"]], original)
        counterpart = next(r for r in actions if r["grid_id"] == original["grid_id"]
                           and r["styles"] == original["styles"])
        delta = changes(reference, adaptive)
        gain = [round(a-b, 12) for a,b in zip(counterpart["objective"], selected["objective"])]
        metrics = ("worst_distance", "mean_distance", "mean_hit")
        reason = next((m for m,d in zip(metrics, gain) if d),
                      "seeded_tie" if delta["decision_changed"] else "same_assignment")
        result[name] = dict(changed=[w.id for w in chosen["words"] if w.answer in delta["added"]
                                     or w.answer in delta["wording"]], selection=reference,
                            changes=delta, under_own_model=original, under_current_model=counterpart,
                            predicted_gain=dict(zip(metrics, gain)), reason=reason,
                            improved=reason not in ("same_assignment", "seeded_tie"))
    return result
