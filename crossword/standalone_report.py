"""Replay frozen development decisions. Never regenerate the original failed report."""
from collections import Counter

from . import facts, guard_report, normalization, safeguards
from .budget import load
from .intervention import reviewed_groups
from .news import DEV_DAY
from .normalization import STYLES
from .storage import ROOT, fingerprint, save

OUT = ROOT / "results/jan2"


def historical():
    record = load(OUT / "history.json")
    # Decisions for the eight reissued pairs are in the January 2 record.
    # The other 29 retain their full original verdicts in the recovery archive.
    previous = {(r["review_id"], r["answer"]):r for r in load(normalization.OUT / "history.json")}
    pairs = {(g["review_id"], p["answer"]):(a,p) for a,g in reviewed_groups() for p in g["pairs"]}
    rows = []
    for row in record["rows"]:
        key = row["review_id"], row["answer"]
        article, pair = pairs.pop(key)
        verdicts = row.get("verdicts", previous[key])
        support = "\n".join(entry[2] for entry in facts.sentences(article).values())
        checks = {s:safeguards.assess(pair["answer"], pair[s], support, verdicts[s]) for s in STYLES}
        if any(checks[s]["upstream"] != row["checks"][s]["upstream"] for s in STYLES):
            raise ValueError("Archived verdict mismatch")
        if any(c["status"] == "unavailable" for c in checks.values()):
            raise ValueError("Historical review no longer complete")
        retained = [s for s in STYLES if checks[s]["status"] == "pass"]
        rows.append(dict(review_id=key[0], answer=key[1], source=row["source"], checks=checks,
                         before=row["result"], after=guard_report.label(len(retained)==2, pair["accepted"]),
                         retained=retained, removed={s:pair[s] for s in row["retained"] if s not in retained}))
    if pairs or len(rows) != 37 or sum("verdicts" in r for r in record["rows"]) != 8:
        raise ValueError("Unexpected historical coverage")
    return dict(original_fingerprint=fingerprint(record), original_passed=record["passed"],
                before=record["counts"], after=Counter(r["after"] for r in rows),
                retained=Counter(len(r["retained"]) for r in rows), rows=rows)


def archived_grid(i, corpus):
    data = load(normalization.OUT / f"fresh{i}.json")
    # Use the same corpus and the actual repair history as the original guarded replay.
    result = safeguards.finish_reviewed(data["rows"], corpus, options=None)
    choices, trace = result["choices"], result["trace"]
    checked = guard_report.validate_assignments(data, choices, {str(a.source.url):a for a in corpus})
    baseline = load(guard_report.OUT / f"fresh{i}.json")
    audit = load(normalization.OUT / "fresh_audit.json")
    counts = Counter()
    for k, row in data["rows"].items():
        for style, decision in trace[k]["variants"].items():
            if decision["upstream"] in ("pass", "reject"):
                reference = audit[f"{i}.{k}.variants.{style}"]
                if reference["answer"] != row["answer"]:
                    raise ValueError("Changed archived reference")
                counts[guard_report.label(decision["status"] == "pass", reference["code"] == "pass")] += 1
    return dict(generated=counts, origins=Counter(log["origin"] for log in trace.values()),
                adjustable=sum(len(v)==2 for v in choices.values()), assignments_checked=checked,
                changes={k:dict(before=baseline["choices"][k], after=v)
                         for k,v in choices.items() if baseline["choices"][k] != v},
                choices=choices, trace=trace)


def main():
    corpus = normalization.articles()
    if any(a.source.published_date != DEV_DAY for a in corpus):
        raise ValueError("Development date required")
    history = historical()
    grids = [archived_grid(i, corpus) for i in (1,2)]
    save(OUT / "standalone.json", dict(historical=history, archived_grids=grids))
    print("Historical diagnostic only. Original", history["before"], "Replay", dict(history["after"]))
    for i, grid in enumerate(grids, 1):
        print("Archive", i, "choice changes", list(grid["changes"]), "legal assignments", grid["assignments_checked"])


if __name__ == "__main__":
    main()
