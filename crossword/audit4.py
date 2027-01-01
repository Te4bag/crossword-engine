"""Batch 4a historical qualification. Reference labels only join after decisions."""
import argparse
from collections import Counter

from . import facts
from .budget import RUN, OUT, LIMITS, Client, Stop, ledger, load, preflight
from .intervention import reviewed_groups
from .news import replay
from .storage import fingerprint, save

SEEDS = (16122026, 16122027)


def lock(live):
    path = RUN / "protocol.json"
    protocol = dict(seeds=list(SEEDS), limits={k: list(v) for k, v in LIMITS.items()},
                    articles=fingerprint([a.model_dump(mode="json") for a in replay()]),
                    model=facts.CREATOR, generator=facts.GENERATOR, judge=facts.JUDGE,
                    gate=dict(coverage=37, max_false_accept=0, min_true_accept=8, legal_grids=2))
    if path.exists() and load(path) != protocol:
        raise ValueError("Development corpus or protocol changed")
    if live:
        preflight()
        if not path.exists():
            save(path, protocol)


def review(client, pairs):
    """No incomplete, duplicate, empty or ill-typed verdict set can reject a candidate."""
    data = client.ask("review", facts.challenge(pairs))
    try:
        return facts.verdicts(data, pairs)
    except ValueError as exc:
        raise Stop("malformed", str(exc)) from exc


def history_groups():
    groups, reference = [], {}
    for a, g in reviewed_groups():
        pairs = []
        for p in g["pairs"]:
            # Legacy type is not known to the judge or used for the decision.
            pair = facts.certify(a, dict(p, kind="name"), original=p["evidence"])
            pairs.append(pair)
            reference[pair.key] = dict(review_id=g["review_id"], stage=g["stage"],
                                       answer=p["answer"], expected=p["accepted"])
        groups.append((g["stage"], pairs))
    batches = []
    for stage in ("original", "repair"):
        for _, pairs in sorted((g for g in groups if g[0] == stage), key=lambda g: -len(g[1])):
            for bucket in batches:
                if (bucket[0] == stage and len(bucket[1]) + len(pairs) <= 5
                        and pairs[0].entry.story not in {p.entry.story for p in bucket[1]}):
                    bucket[1].extend(pairs)
                    break
            else:
                batches.append((stage, list(pairs)))
    if len(reference) != 37 or len(batches) > 10:
        raise ValueError("Unexpected historical coverage")
    return [ps for _, ps in batches], reference


def usage():
    fields = ("phase", "kind", "signature", "prompt_tokens", "completion_tokens", "reasoning_tokens",
              "total_tokens", "seconds", "error", "reserve")
    save(OUT / "usage.json", [{k: r.get(k) for k in fields} for r in ledger()])


def run(live=False):
    lock(live)
    client = Client("history", live)
    batches, reference = history_groups()
    results = []
    for i, pairs in enumerate(batches, 1):
        try:
            decisions = review(client, pairs)
        except Stop as exc:
            if exc.category == "unavailable":
                raise
            decisions = {p.key: dict(status=exc.category, reason=str(exc)) for p in pairs}
        for p in pairs:
            row = dict(reference[p.key], batch=i, **decisions[p.key])
            if "verdict" in row:
                accepted = row["verdict"] == "pass"
                row["status"] = ("true_" if accepted == row["expected"] else "false_") + (
                    "accept" if accepted else "reject")
            results.append(row)
        save(RUN / "history.json", results)
    save(OUT / "history.json", results)
    usage()
    print("Historical results", Counter(r["status"] for r in results))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true")
    run(parser.parse_args().live)
