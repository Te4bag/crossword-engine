"""Offline Batch 3 results. Count states for accuracy and signatures for billing."""
import csv
import json
import re
from collections import Counter, defaultdict

from . import ablation
from .report import paired
from .storage import ROOT, local

OUT = ROOT / "results/b3"
ARMS = ("A", "B", "C", "D", "masked")
CONTRASTS = [("masked", "A"), ("A", "B"), ("C", "D"), ("A", "C"), ("B", "D")]


def exposure(state, requests):
    """B has exactly the restricted reading from A. Count texts with a whole-word match."""
    news = json.loads(requests[state["requests"]["B"]][1]["content"])["news"]
    term = re.compile(r"\b" + re.escape(state["answer"]) + r"\b", re.I)
    titles = sum(bool(term.search(r["headline"])) for r in news)
    bodies = sum(bool(term.search(r.get("body", ""))) for r in news)
    if bool(titles) != state["headline_visible"]:
        raise ValueError("Batch 2 headline label differs from actual reading")
    return dict(headline_hits=titles, permitted_body_hits=bodies)


def score(states, records):
    rows = []
    for state in states:
        row = {k: v for k, v in state.items() if k != "requests"}
        for arm in ARMS:
            key = state["requests"].get(arm)
            record = records[key] if key else None
            usable = record is not None and not record["error"]
            row[arm + "_id"] = key
            row[arm + "_guess"] = (record["guess"] or "PASS") if usable else None
            row[arm + "_correct"] = record["guess"] == row["answer"] if usable else None
        rows.append(row)
    return rows


def contrast(rows, before, after):
    eligible = [r for r in rows if r[before + "_id"] and r[after + "_id"]]
    pairs = [(r[before + "_correct"], r[after + "_correct"]) for r in eligible]
    counts = paired(pairs)
    valid = len(pairs) - counts["unavailable"]
    changes = sum(r[before + "_guess"] != r[after + "_guess"]
                  for r, pair in zip(eligible, pairs) if None not in pair)
    delta = counts["improved"] - counts["worsened"]
    return dict(eligible=len(pairs), scored=valid, **counts, changed_guesses=changes,
                change_pp=round(100 * delta / valid, 2) if valid else None)


def accuracy(rows, arm):
    scores = [r[arm + "_correct"] for r in rows if r[arm + "_id"]]
    return dict(correct=scores.count(True), scored=len(scores) - scores.count(None),
                unavailable=scores.count(None))


def grouped(rows, *fields, arms=("A",)):
    groups = defaultdict(list)
    for row in rows:
        groups["/".join(str(row[f]) for f in fields)].append(row)
    return {k: {arm: accuracy(group, arm) for arm in arms} for k, group in groups.items()}


def ledger(states, records):
    uses = Counter(key for state in states for key in state["requests"].values())
    arms = {key: arm for state in states for arm, key in state["requests"].items()}
    fields = ("prompt_tokens", "completion_tokens", "total_tokens", "neurons", "seconds")
    return [dict(request_id=key, condition=arms[key], uses=uses[key],
                 status=record["error"] or "parsed", **{f: record.get(f) for f in fields})
            for key, record in records.items()]


def summarize(rows, calls):
    usage, distinct = {}, {}
    for arm in ARMS:
        unique = {r[arm + "_id"]: r for r in rows if r[arm + "_id"]}
        distinct[arm] = accuracy(unique.values(), arm)
        subset = [c for c in calls if c["condition"] == arm]
        usage[arm] = dict(calls=len(subset), status=Counter(c["status"] for c in subset))
        for field in ("prompt_tokens", "completion_tokens", "total_tokens", "neurons", "seconds"):
            values = [c[field] for c in subset]
            usage[arm][field] = round(sum(values), 6) if None not in values else None
    factors = ("headline_visible", "style", "in_topic", "revealed", "fraction", "kind")
    return dict(states={a: accuracy(rows, a) for a in ARMS}, distinct=distinct,
                paired={a + "_to_" + b: contrast(rows, a, b) for a, b in CONTRASTS},
                by_persona=grouped(rows, "persona", arms=ARMS),
                by_access=grouped(rows, "in_topic", arms=ARMS),
                baseline={f: grouped(rows, f) for f in factors},
                interaction=grouped(rows, "headline_visible", "style", arms=ARMS),
                usage=usage)


def write_csv(name, rows):
    with local(OUT / name).open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main():
    states, requests, originals = ablation.design()
    capacity = ablation.preflight(states, requests, originals)
    ablation.check_manifest(states, capacity)
    records = ablation.collect(states, requests, originals)
    rows = score(states, records)
    for row, state in zip(rows, states, strict=True):
        row.update(exposure(state, requests))
    calls = ledger(states, records)
    summary = summarize(rows, calls)
    summary["capacity"] = capacity
    write_csv("attempts.csv", rows)
    write_csv("requests.csv", calls)
    local(OUT / "summary.json").write_text(
        json.dumps(summary, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(json.dumps(summary["paired"], indent=2))


if __name__ == "__main__":
    main()
