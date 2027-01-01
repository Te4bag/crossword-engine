"""Batch 3b. Match the alternate approved wording to each labelled development state."""
import argparse
import csv
import itertools
import random
from collections import Counter

from . import ablation, ablation_report, baseline, game
from .ablation import load
from .contracts import Candidate, PlayerView, reading_pack
from .news import DEV_DAY, replay
from .storage import ROOT, RUNS, fingerprint, local, save

RUN = RUNS / "b3b"
OUT = ROOT / "results/b3b"
STYLES = ("direct", "indirect")


def write_table(name, rows):
    with local(OUT / name).open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def reviewed_groups():
    """Bind each verdict to its complete original group, including both clue texts."""
    articles = {str(a.source.url): a for a in replay()}
    decisions = load(ROOT / "results/b2/review.json")
    for group in load(ROOT / "results/b2/candidates.json")["reviews"]:
        article = articles[group["source"]]
        objects = [{k: p[k] for k in ("answer", "direct", "indirect", "evidence")}
                   for p in group["pairs"]]
        key = fingerprint(objects)[:16]
        if key != group["review_id"]:
            raise ValueError("Unrecognized candidate text")
        for item, pair in zip(objects, group["pairs"], strict=True):
            Candidate(article=article, **item)
            label = decisions[group["stage"]][key][item["answer"]]
            if label != pair["review"] or pair["accepted"] != (label in ("common", "name")):
                raise ValueError("Inconsistent development review")
        yield article, group


def design():
    states, previous, originals = ablation.design()
    cap = ablation.preflight(states, previous, originals)
    ablation.check_manifest(states, cap)
    prior = cap["prior_neurons"] + sum(load(ablation.RUN / "calls" / (k + ".json"))["neurons"]
                                       for k in previous)
    selected = {p["selected"]: p for _, r in reviewed_groups() for p in r["pairs"]
                if p["selected"] and p["accepted"]}
    articles = sorted(replay(), key=lambda a: fingerprint(str(a.source.url)))
    requests, rows = {}, []
    for s in states:
        pair = selected[s["word"]]
        if pair["answer"] != s["answer"] or pair[s["style"]] != s["clue"]:
            raise ValueError("Original clue does not match selected pair")
        view = PlayerView(persona=s["persona"], topic=s["topic"], clue=s["clue"],
                          pattern=s["pattern"], news=reading_pack(articles, s["persona"], "permitted"))
        row = {k: v for k, v in s.items() if k not in ("requests", "clue", "kind", "fraction")}
        row.update(ablation_report.exposure(s, previous))
        row["available"] = bool(row["headline_hits"] or row["permitted_body_hits"])
        for style in STYLES:
            prompt = game.player_messages(view.model_copy(update={"clue": pair[style]}), DEV_DAY)
            key = baseline.request_signature(prompt)
            row[style + "_id"] = key
            row[style + "_clue"] = pair[style]
            if style == s["style"]:
                if key != s["requests"]["A"]:
                    raise ValueError("Original prompt changed")
            else:
                requests[key] = prompt
        if baseline.request_signature(game.unlabelled_player_messages(view, DEV_DAY)) != s["requests"]["B"]:
            raise ValueError("Unlabelled prompt differs from Batch 3 B")
        rows.append(row)
    if len(requests) != 24 or requests.keys() & (previous.keys() | originals.keys()):
        raise ValueError("Expected 24 distinct new prompts")
    stress = sum(map(ablation.estimate, requests.values()))
    capacity = dict(prior_neurons=round(prior, 5), new_calls=len(requests),
                    stress_neurons=round(stress, 5), projected_total=round(prior + stress, 5))
    return rows, requests, originals, capacity


def assignments(rows):
    """One shared variant per entry across readers. No simulated state transitions."""
    words = sorted({r["word"] for r in rows})
    readers = list(dict.fromkeys(r["persona"] for r in rows))
    if any(r[s + "_correct"] is None for r in rows for s in STYLES):
        return []
    output = []
    for choices in itertools.product(STYLES, repeat=len(words)):
        styles = dict(zip(words, choices))
        scores = {p: sum(r[styles[r["word"]] + "_correct"] for r in rows if r["persona"] == p)
                  for p in readers}
        output.append(dict(**styles, direct_count=choices.count("direct"), **scores,
                           total=sum(scores.values()), in_target=sum(5 <= v <= 6 for v in scores.values())))
    return output


def mark_balanced(combos, rows):
    """Mark the same best four-four splits as Batch 2 before seeded tie breaking."""
    items = {r["word"]: r for r in rows}
    def gap(c):
        votes = {word: (1 if c[word] == "direct" else -1) for word in items}
        headlines = sum(votes[k] for k, r in items.items() if r["headline_visible"])
        topic = Counter()
        for k, r in items.items():
            topic[r["topic"]] += votes[k]
        return abs(headlines), sum(map(abs, topic.values()))

    best = min(gap(c) for c in combos if c["direct_count"] == 4)
    for c in combos:
        c["balanced"] = c["direct_count"] == 4 and gap(c) == best


def report(rows, records):
    for row in rows:
        for style in STYLES:
            rec = records[row[style + "_id"]]
            row[style + "_guess"] = (rec["guess"] or "PASS") if not rec["error"] else None
            row[style + "_correct"] = rec["guess"] == row["answer"] if not rec["error"] else None
    write_table("matched.csv", rows)
    combos = assignments(rows)
    if combos:
        mark_balanced(combos, rows)
        write_table("assignments.csv", combos)
        readers = list(dict.fromkeys(r["persona"] for r in rows))
        print("Shared score vectors", Counter(tuple(c[p] for p in readers) for c in combos))
    for available in (True, False, None):
        subset = [r for r in rows if available is None or r["available"] == available]
        print("Available", available, ablation_report.contrast(subset, "indirect", "direct"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--live", action="store_true")
    mode.add_argument("--preflight", action="store_true")
    args = parser.parse_args()
    rows, requests, records, capacity = design()
    print("Cloudflare", capacity, flush=True)
    if args.preflight:
        return
    if args.live and capacity["projected_total"] > ablation.DAILY_NEURONS:
        raise ValueError("Projected free capacity exceeded")
    order = sorted(requests)
    random.Random(baseline.SEED).shuffle(order)
    manifest = dict(rows=rows, order=order, capacity=capacity)
    path = RUN / "player.json"
    if path.exists() and load(path) != manifest:
        raise ValueError("Inputs changed since first collection")
    if args.live and not path.exists():
        save(path, manifest)
    ledger = []
    for key in order:
        path = RUN / "calls" / (key + ".json")
        try:
            rec = baseline.recorded_request(requests[key], path, args.live)
        except RuntimeError:
            rec = load(path)
            if rec["error"] not in ("malformed", "incomplete"):
                raise
        records[key] = rec
        ledger.append(dict(request_id=key, **{k: rec.get(k) for k in (
            "error", "prompt_tokens", "completion_tokens", "total_tokens", "neurons", "seconds")}))
    write_table("player_usage.csv", ledger)
    report(rows, records)
    print("Additional neurons", sum(r["neurons"] for r in ledger))


if __name__ == "__main__":
    main()
