"""Offline audit of Batch 3b decisions, including recovery coverage and grid yield."""
import csv
import json
from collections import Counter

from . import baseline, grid, reviewer
from .contracts import Candidate
from .intervention import OUT, reviewed_groups

# Manual primary defect groups from the Batch 3 candidate audit. Only used AFTER review.
DEFECTS = {
    "outside": "ARCHERY BADMINTON WRESTLING BURJ REEL ANAND RANBIR SALMAN ZEN",
    "ambiguous": "GILL SIRAJ SHOOTING SQUASH BIGG SCOUTOP YUNG",
    "fact": "CANADA COLORS LAKH CBAM",
    "role": "WHITES JITENDRA BABA",
    "repeat": "KIRAN",
}


def defect(row):
    if row["expected_accept"] == "True":
        return "eligible"
    if row["answer"] == "KHAN":
        return "outside" if row["stage"] == "original" else "fact"
    return next(k for k, names in DEFECTS.items() if row["answer"] in names.split())


def read(name):
    with (OUT / name).open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def pool_check(rows):
    """Only consider archived repairs a given policy would have triggered."""
    original_ok = {r["source"] for r in rows if r["stage"] == "original" and r["accepted"] == "True"}
    needs = {r["source"] for r in rows} - original_ok
    missing = needs - {r["source"] for r in rows if r["stage"] == "repair"}
    decisions = {(r["review_id"], r["answer"]): r for r in rows}
    entries, trusted = [], []
    for article, g in reviewed_groups():
        if g["stage"] == "repair" and g["source"] not in needs:
            continue
        for p in g["pairs"]:
            row = decisions[g["review_id"], p["answer"]]
            if row["accepted"] != "True":
                continue
            c = Candidate(article=article, **{k: p[k] for k in ("answer", "direct", "indirect", "evidence")})
            entries.append(grid.Entry(c, row["decision"]))
            if p["accepted"]:
                trusted.append(grid.Entry(c, p["review"]))

    def try_grid(pool):
        if len({e.story for e in pool}) < 8 or len({e.kind for e in pool}) < 2:
            return []
        try:
            layout = grid.arrange(pool, baseline.SEED)
        except ValueError:
            return []
        return [p.entry.answer for p in layout]

    return dict(repair_stories=len(needs), missing_repairs=len(missing), entries=len(entries),
                stories=len({e.story for e in entries}), first_grid=try_grid(entries),
                trusted_stories=len({e.story for e in trusted}), trusted_grid=try_grid(trusted))


def counts(rows):
    result = Counter(dict(true_accept=0, false_accept=0, false_reject=0, true_reject=0))
    result.update(r["result"] for r in rows)
    return result


def checks(rows):
    """Diagnostic only. See what was lost to citation errors vs model judgements."""
    bodies = {g["review_id"]: a.body for a, g in reviewed_groups()}
    codes = [r for r in rows if r["code"] in reviewer.ACCEPT]
    solves = [r for r in codes if r["answer"] == r["direct_guess"] == r["indirect_guess"]]
    stages = dict(model_code=codes, both_solved=solves)
    if "quote1" in rows[0]:
        stages["distinct_quotes_anywhere_in_body"] = [
            r for r in solves if r["quote1"] != r["quote2"] and all(
                len(r[k].split()) >= 2 and r[k] in bodies[r["review_id"]] for k in ("quote1", "quote2"))]
    return {stage: dict(valid_kept=sum(r["expected_accept"] == "True" for r in group),
                        invalid_kept=sum(r["expected_accept"] == "False" for r in group))
            for stage, group in stages.items()}


def statistics(name):
    rows = read(name + ".csv")
    ledger = read(name + "_usage.csv")
    tokens = {k: sum(int(r[k]) for r in ledger)
              for k in ("prompt_tokens", "completion_tokens", "reasoning_tokens", "total_tokens")}
    by_category = {k: counts([r for r in rows if defect(r) == k]) for k in ["eligible", *DEFECTS]}
    by_stage = {k: counts([r for r in rows if r["stage"] == k]) for k in ("original", "repair")}
    projected_calls = 5 * (15 + len(ledger))
    projected_tokens = 5 * (17312 + tokens["total_tokens"])
    return dict(counts=counts(rows), by_category=by_category, by_stage=by_stage, checks=checks(rows),
                decisions=Counter(r["decision"] for r in rows), recovery=pool_check(rows),
                tokens=tokens, five_date_calls=projected_calls, five_date_tokens=projected_tokens)


if __name__ == "__main__":
    report = {k: statistics(k) for k in ("review", "evidence")}
    rendered = json.dumps(report, indent=2)
    (OUT / "qualification.json").write_text(rendered + "\n", encoding="utf-8")
    print(rendered)
