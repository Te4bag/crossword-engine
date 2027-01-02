"""Join post-lock judgments and calculate fresh and retrospective diagnostics."""
import re
from collections import Counter

from . import jan2, normalization, repair41
from .budget import load
from .storage import ROOT, fingerprint, save

OUT = jan2.OUT


def normalize(text):
    return re.sub(r"\s+", " ", text.casefold()).strip()


def archived_texts():
    previous = set()
    for review in load(ROOT / "results/b2/candidates.json")["reviews"]:
        for item in review["pairs"]:
            previous.update(normalize(item[s]) for s in jan2.STYLES)
    for i in (1, 2):
        for r in load(ROOT / f"results/b4a/build{i}.json")["candidates"]:
            previous.update(normalize(r[s]) for s in jan2.STYLES)
        for r in load(normalization.OUT / f"fresh{i}.json")["rows"].values():
            for field in ("original", "variants"):
                previous.update(normalize(v.get("text") or "") for v in r[field].values())
    return previous


def inspect(build, labels, archived):
    counts, defects, audited, masks, repeats = Counter(), [], {}, [], []
    if set(labels) != set(build["rows"]):
        raise ValueError("Audit keys differ from locked layout")
    for k,row in build["rows"].items():
        trace = build["trace"][k]
        mask = trace["origin"] == "mask"
        if set(labels[k]) != set(jan2.STYLES) | ({"mask"} if mask else set()):
            raise ValueError("Missing audit")
        good = []
        for s,v in row["variants"].items():
            tag = labels[k][s][0]
            text = v.get("text") or ""
            if (tag=="abstain") != (not text.strip()):
                raise ValueError("Unexpected empty wording")
            if tag=="abstain":
                counts["abstain"] += 1
                continue
            if normalize(text) in archived:
                repeats.append([k,s])
            counts["nonempty"] += 1
            counts["source_audit_pass"] += int(tag=="pass")
            counts["reviewed"] += int("support" in v)
            if trace["variants"][s]["status"] == "pass":
                counts["generated_retained"] += 1
                if tag=="pass":
                    counts["generated_audit_pass"] += 1
                    good.append(s)
                else:
                    defects.append([row["answer"],s,tag])
        if "fallback" in trace:
            counts["mask_attempts"] += 1
        if mask:
            masks.append(row["answer"])
            if labels[k]["mask"][0] == "pass":
                good.append("mask")
            else:
                defects.append([row["answer"],"mask",labels[k]["mask"][0]])
        audited[row["answer"]] = good
    choices = build["choices"]
    pairs = sum(len(v)==2 for v in choices.values())
    return dict(counts=counts, masks=masks, repeated_generated_text=repeats, nominal_pairs=pairs,
                nominal_partial_combinations=2**pairs, complete_assignments=build["summary"]["assignments"],
                audited_retained=audited, audited_pairs=sum(len(v)==2 for v in audited.values()),
                audited_coverage=sum(bool(v) for v in audited.values()), retained_defects=defects,
                passed=all(audited.values()) and not defects and bool(build["summary"]["assignments"]))


def main():
    fresh = load(OUT / "fresh.json")
    audit = load(OUT / "source_audit.json")
    if fingerprint(fresh) != audit["lock"]:
        raise ValueError("Post-lock audit requires identical wording and decisions")
    archived = archived_texts()
    builds = [inspect(b,audit[str(i)],archived) for i,b in enumerate(fresh["builds"],1)]
    corpus = normalization.articles()
    replay = []
    for i,r in enumerate(load(OUT/"standalone.json")["archived_grids"],1):
        _,rows,layout = repair41.prepare(i)
        replay.append(jan2.difficulty(dict(layout, rows=rows, choices=r["choices"]),
                      corpus[:11] if i==1 else corpus[11:], jan2.SEEDS[i-1])["summary"])
    result = dict(fresh=builds, archived_only=replay, passed=all(b["passed"] for b in builds))
    save(OUT / "assessment.json", result)
    for i,b in enumerate(builds,1):
        print("PASS" if b["passed"] else "FAIL", f"grid {i}, expected 8 valid and zero defects.",
              f"Actual {b['audited_coverage']} valid, {len(b['retained_defects'])} defects.")


if __name__=="__main__":
    main()
