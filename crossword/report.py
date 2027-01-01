"""Rebuild descriptive pilot results from cached observations, without network access."""
import argparse
import json
from collections import Counter
from datetime import datetime
from itertools import product
from math import ceil
from statistics import median

from .contracts import Trial
from .fixtures import PAIRS
from .pilot import CONDITIONS, PILOT, STYLES
from .storage import save


def paired(pairs):
    counts = dict(improved=0, worsened=0, both_correct=0, both_wrong=0, unavailable=0)
    for before, after in pairs:
        if before is None or after is None:
            counts["unavailable"] += 1
        elif before == after:
            counts["both_correct" if after else "both_wrong"] += 1
        else:
            counts["improved" if after else "worsened"] += 1
    return counts


def summarize(rows):
    responses = [r for r in rows if r.correct is not None]
    times = sorted(r.seconds for r in responses)
    answers = {(r.item, r.style, r.condition): r.correct for r in responses}
    if len(answers) != len(responses):
        raise ValueError("Duplicate pilot observation")
    items = range(1, 7)

    def totals(selected):
        return {"correct": sum(r.correct for r in selected), "n": len(selected)}

    def contrast(a, b):
        return paired((answers.get((i, s, a)), answers.get((i, s, b))) for i in items for s in STYLES)

    return {
        "expected": 36, "attempted": len(rows), "observed": totals(responses),
        "errors": dict(Counter(r.error for r in rows if r.error)),
        "latency_seconds": {"median": median(times), "p95": times[ceil(.95*len(times))-1],
                            "max": max(times)} if times else None,
        "tokens_reported": {
            k: sum(getattr(r, k) for r in rows if getattr(r, k) is not None)
            if any(getattr(r, k) is not None for r in rows) else None
            for k in ("prompt_tokens", "completion_tokens")
        },
        "cells": {f"{s}/{c}": totals([r for r in responses if r.style == s and r.condition == c])
                  for s in STYLES for c in CONDITIONS},
        "indirect_to_direct": {
            c: paired((answers.get((i, "indirect", c)), answers.get((i, "direct", c))) for i in items)
            for c in CONDITIONS
        },
        "no_news_to_headlines": contrast("no_news", "headlines"),
        "headlines_to_permitted": contrast("headlines", "permitted"),
        "no_news_to_permitted": contrast("no_news", "permitted"),
    }


def read_trials(folder):
    return [Trial.model_validate_json(p.read_bytes()) for p in sorted(folder.glob("[1-6]-*.json"))]


def operational(rows, calls):
    """Count *all* HTTP attempts for usage. Exclude pacing from per-request latency."""
    times = sorted(r["seconds"] for r in calls)
    elapsed = (datetime.fromisoformat(calls[-1]["utc"]) -
               datetime.fromisoformat(calls[0]["utc"])).total_seconds() + calls[0]["seconds"]
    limits = [r["limits"] for r in calls if r.get("limits")]
    first = {}
    for call in calls:
        first.setdefault(call["key"], call["error"])
    return {
        "calls": len(calls),
        "first_attempts_with_errors": sum(error is not None for error in first.values()),
        "call_errors": dict(Counter(c["error"] for c in calls if c["error"])),
        "elapsed_s": round(elapsed, 2),
        "median_s": median(times), "p95_s": times[ceil(.95 * len(times)) - 1], "max_s": max(times),
        "passes": sum(r.guess == "" for r in rows),
        "wrong_length": sum(bool(r.guess) and len(r.guess) != len(PAIRS[r.item-1][1]) for r in rows),
        "tokens": {k: sum(c["usage"].get(k) or 0 for c in calls)
                   for k in ("prompt_tokens", "completion_tokens")},
        "quota_values": {k: sorted({l[k] for l in limits if k in l}) for k in ("tpm", "rpd")},
        "last_quota": limits[-1] if limits else {},
    }


def compare_runs(before, after):
    """Require identical experimental inputs. A missing output is neither correct nor incorrect."""
    arms = []
    design = None
    outputs = {}
    keys = list(product(range(1, 7), STYLES, CONDITIONS))
    for folder in (before, after):
        manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
        model = manifest.pop("model")
        if model in outputs or (design is not None and manifest != design):
            raise ValueError("Expected different models with identical experimental settings")
        design = manifest
        rows = read_trials(folder)
        calls = [json.loads(line) for line in (folder / "calls.jsonl").read_text(encoding="utf-8").splitlines()]
        arm = {(r.item, r.style, r.condition): r.correct for r in rows}
        if len(rows) != len(keys) or set(arm) != set(keys) or any(r.model != model for r in rows):
            raise ValueError("Expected one recorded trial per item, style and condition")
        arms.append(arm)
        outputs[model] = dict(summary=summarize(rows), operations=operational(rows, calls))
    first, second = arms
    return {"models": outputs, "order": list(outputs),
            "paired": paired((first[k], second[k]) for k in keys),
            "by_condition": {c: paired((first[k], second[k]) for k in keys if k[2] == c)
                             for c in CONDITIONS}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compare", nargs=2, metavar=("RUN_A", "RUN_B"))
    args = parser.parse_args()
    if args.compare:
        before, after = (PILOT / name for name in args.compare)
        report = compare_runs(before, after)
        save(PILOT / f"comparison-{before.name}-{after.name}.json", report)
        print(json.dumps(report, indent=2))
        return
    for manifest in sorted(PILOT.glob("*/manifest.json")):
        folder = manifest.parent
        model = json.loads(manifest.read_text(encoding="utf-8"))["model"]
        rows = read_trials(folder)
        report = summarize(rows)
        save(folder / "summary.json", report)
        print(model, folder.name, "PASS" if report["observed"]["n"] == 36 else "INCOMPLETE",
              json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
