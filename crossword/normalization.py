"""Batch 4a.1 offline recovery. The audit is evaluation input only."""
import csv
import re
from collections import Counter

from . import facts
from .budget import OUT as ARCHIVE, RUN as PREVIOUS, load
from .build4 import distinct, replay, url
from .storage import ROOT, RUNS, save

OUT = ROOT / "results/b4a1"
RUN = RUNS / "b4a1"
STYLES = ("direct", "indirect")


def articles():
    return distinct(replay() + replay(PREVIOUS / "expansion.json"))


def normalize(word):
    if not isinstance(word, str) or not re.fullmatch("[A-Za-z]{3,9}", word):
        raise ValueError("Expected one ASCII word of 3-9 letters")
    return word.upper()


def recover():
    sources = {url(a): a for a in articles()}
    with (OUT / "casing_audit.csv").open(encoding="utf-8", newline="") as f:
        reviews = {r["row"]: r for r in csv.DictReader(f)}
    report = {}
    for n in (1, 2):
        rows = load(ARCHIVE / f"build{n}.json")["candidates"]
        seen, survivors, raw = set(), set(), []
        for i, r in enumerate(rows, 1):
            key = f"{n}.{i}"
            article = sources[r["source"]]
            item = dict(row=key, original=r["answer"], source=r["source"])
            raw.append(item)
            try:
                word = normalize(r["answer"])
                pair = facts.certify(article, dict(r, answer=word))
            except ValueError as exc:
                item.update(status="structural", reason=str(exc))
                continue
            content = (r["source"], word, r["direct"], r["indirect"])
            if content in seen:
                item.update(status="duplicate")
                continue
            seen.add(content)
            item.update(normalized=word, spans=pair.spans)
            if "key" in r:
                item.update(status="already_eligible")
                continue
            review = reviews.pop(key)
            kept = [s for s in STYLES if review[s] == "pass"]
            item.update(status="recovered", retained=kept, reason=review["reason"])
            if kept:
                survivors.add((r["source"], word))
        recovered = [r for r in raw if r["status"] == "recovered"]
        counts = Counter(len(r["retained"]) for r in recovered)
        summary = dict(raw=len(rows), structurally_recovered=len(recovered), both=counts[2],
                       one=counts[1], neither=counts[0], valid_clues=2*counts[2]+counts[1],
                       unique_answer_stories=len(survivors),
                       distinct_pair_answers=len({(r["source"], r["normalized"]) for r in recovered
                                                  if len(r["retained"]) == 2}))
        report[f"build{n}"] = dict(summary=summary, objects=raw)
        print(n, summary)
    if reviews:
        raise ValueError("Unused casing audit rows")
    save(OUT / "normalized.json", report)


if __name__ == "__main__":
    recover()
