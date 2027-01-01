"""Batch 3b calibration. Only the offline scorer receives the human decisions."""
import argparse
import time
from collections import Counter

from . import baseline, development, reviewer
from .intervention import RUN, load, reviewed_groups, write_table
from .storage import RUNS

# Same day's quote generation, passage probes and four archived repair calls.
def previous_usage():
    return [load(p) for folder in (RUNS / "b1c6/creator", RUNS / "b1c6/passages", baseline.RUN / "repairs")
            for p in folder.glob("*.json")]


def capacity(prior, calls, tokens_per_call):
    requests = len(prior) + calls
    tokens = sum(r["total_tokens"] for r in prior) + tokens_per_call * calls
    print("Groq projected calls", requests, "tokens", tokens, flush=True)
    if requests > 100 or tokens > 200_000:
        raise ValueError("Insufficient projected daily quota")


def usage(path, record):
    return dict(call=path.stem, **{k: record.get(k) for k in (
        "prompt_tokens", "completion_tokens", "reasoning_tokens", "total_tokens", "seconds")})


def review_batches(groups, directory, stage, live, ledger, *, evidence=False):
    rows = []
    for i, batch in enumerate(reviewer.batches(groups), 1):
        prompt, lookup = reviewer.prepare(batch, baseline.SEED + i, evidence=evidence)
        path = directory / f"{stage}-{i}.json"
        if live and not path.exists() and ledger:
            time.sleep(max(12, ledger[-1]["total_tokens"] * 60 / 8000 + 2))
        rec = reviewer.call(prompt, path, live=live, evidence=evidence)
        ledger.append(usage(path, rec))
        print(stage, i, len(lookup), "pairs", rec["total_tokens"], "tokens", rec["limits"], flush=True)
        verdicts = reviewer.adjudicate(rec["text"], lookup, evidence=evidence)
        for c, verdict in zip(lookup.values(), verdicts, strict=True):
            rows.append(dict(stage=stage, call=path.stem, source=str(c.article.source.url), **verdict))
    return rows


def qualification(live=False, evidence=False):
    groups = list(reviewed_groups())
    tasks = {stage: [(a, g["pairs"]) for a, g in groups if g["stage"] == stage]
             for stage in ("original", "repair")}
    # One failed JSON-mode probe, no token report. Reserve a full minute of quota.
    prior = previous_usage() + [dict(total_tokens=8000)]
    if evidence:
        prior.extend(load(p) for p in (RUN / "strict").glob("*.json"))
    capacity(prior, sum(len(reviewer.batches(gs)) for gs in tasks.values()), 8000)
    directory = RUN / ("evidence" if evidence else "strict")
    ledger, rows = [], []
    for stage, group in tasks.items():
        rows.extend(review_batches(group, directory, stage, live, ledger, evidence=evidence))
    gold = {(g["stage"], g["source"], p["answer"]): (p, g["review_id"])
            for _, g in groups for p in g["pairs"]}
    if len(rows) != 37 or len(gold) != 37:
        raise ValueError("Expected all 37 reviewed development pairs")
    for row in rows:
        pair, key = gold.pop((row["stage"], row["source"], row["answer"]))
        expected = pair["accepted"]
        result = ("true_" if expected == row["accepted"] else "false_") + (
            "accept" if row["accepted"] else "reject")
        row.update(review_id=key, expected_accept=expected, human_review=pair["review"], result=result)
    prefix = "evidence" if evidence else "review"
    write_table(prefix + ".csv", rows)
    write_table(prefix + "_usage.csv", ledger)
    print(Counter(row["result"] for row in rows), sum(r["total_tokens"] for r in ledger), "tokens")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--live", action="store_true")
    cli.add_argument("--evidence", action="store_true")
    args = cli.parse_args()
    qualification(args.live, args.evidence)
