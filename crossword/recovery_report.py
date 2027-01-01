"""Matched qualification, independent source-check outcomes and request accounting."""
import json
from collections import Counter

import check_puzzle

from . import facts, grid
from .audit4 import SEEDS
from .budget import load, ledger
from .clue_review import LIMITS
from .normalization import OUT, RUN, ARCHIVE, STYLES, articles
from .news import DEV_DAY
from .qualification_report import defect
from .report4 import totals
from .storage import save


def normalized_pools():
    """Retrospective upper bound using the audits. Never feed these decisions to generation."""
    before = load(ARCHIVE / "source_audit.json")
    recovered = load(OUT / "normalized.json")
    sources = {str(a.source.url): a for a in articles()}
    result, all_new = {}, set()
    for n, seed in enumerate(SEEDS, 1):
        name = f"build{n}"
        old = load(ARCHIVE / f"{name}.json")["candidates"]
        previous, extra, pool = set(), set(), []
        for raw, checked in zip(old, recovered[name]["objects"], strict=True):
            identity = raw["source"], checked.get("normalized")
            if "key" in raw and before[raw["key"]]["decision"] == "pass":
                previous.add(identity)
            elif len(checked.get("retained", [])) == 2:
                extra.add(identity)
            else:
                continue
            pair = facts.certify(sources[raw["source"]], dict(raw, answer=identity[1]))
            pool.append(pair.entry)
        try:
            grid.arrange(pool, seed, max_nodes=35000)
            status = "feasible"
        except grid.SearchLimit:
            status = "node_limit"
        except ValueError:
            status = "no_layout"
        all_new.update(extra)
        result[name] = dict(**recovered[name]["summary"],
                            stories_before=len({s for s, _ in previous}),
                            stories_after=len({s for s, _ in previous | extra}),
                            audited_pair_layout=status)
    result["distinct_restored_pair_answers_across_builds"] = len(all_new)
    return result


def archive():
    rows = load(OUT / "history.json")
    history = {(r["review_id"], r["answer"]):r for r in load(ARCHIVE/"history.json")}
    shared = [history[r["review_id"], r["answer"]] for r in rows if r["status"] != "unavailable"]
    by_defect = {}
    issues = Counter()
    for r in rows:
        key = defect(dict(r,expected_accept=str(r["expected"])))
        by_defect.setdefault(key,Counter())[r["status"]] += 1
        for s in STYLES:
            v = r[s]
            if v["status"] not in ("pass","reject"):
                issues[v["status"]] += 1
            else:
                category = (v["grounded"], v["discriminating"])
                issues[{(True,True):"pass",(True,False):"uniqueness",
                        (False,True):"grounding",(False,False):"both"}[category]] += 1
    return dict(prior_on_shared=Counter(r["status"] for r in shared),
                current=Counter(r["status"] for r in rows), by_category=by_defect,
                clues=issues, retained_variants=Counter(r["retained"] for r in rows))


def fresh(n, audit):
    data = load(OUT/f"fresh{n}.json")
    sources = {str(a.source.url):a for a in articles()}
    checked, stage, reasons = Counter(), Counter(), Counter()
    choices, words = {}, []
    for k,row in data["rows"].items():
        valid = []
        for step in ("original","variants"):
            for s,v in row[step].items():
                stage[step+"_"+v["status"]] += 1
                if not v.get("text"):
                    continue
                label = audit[f"{n}.{k}.{step}.{s}"]
                if label["answer"] != row["answer"]:
                    raise ValueError("Changed audit key")
                good = label["code"] == "pass"
                if v["status"] in ("pass","reject"):
                    yes = v["status"]=="pass"
                    checked[("true" if good==yes else "false")+("_accept" if yes else "_reject")] += 1
                if step=="variants" and v["status"]=="pass":
                    if good:
                        valid.append(s)
                    else:
                        reasons[label["code"]] += 1
        choices[k] = valid
        source = sources[row["source"]].source.model_dump(mode="json")
        words.append(dict(id=k, direction="down" if row["down"] else "across",
            row=row["row"], col=row["col"], answer=row["answer"], source=source,
            topic=row["topic"],clue=""))
    for s in STYLES:
        for w in words:
            options = data["variants"][w["id"]]
            if not options:
                break
            w["clue"] = options[s] if s in options else next(iter(options.values()))
        else:
            errors = check_puzzle.check(dict(grid=data["grid"], puzzle_id="layout-only",
                news_date=DEV_DAY.isoformat(), words=words, plays=[
                    dict(persona=p, attempts=[], gave_up=False, words_solved=0) for p in check_puzzle.LIMIT]))
            if errors:
                raise ValueError(errors)
    valid_counts = Counter(len(v) for v in choices.values())
    return dict(generated_status=stage, review_vs_source=checked, defects=reasons,
                automated={k:data[k] for k in ("stories","adjustable","fixed","assignments")},
                audited=choices, audited_adjustable=valid_counts[2], audited_fixed=valid_counts[1],
                missing=valid_counts[0], legal_options=2**valid_counts[2] if not valid_counts[0] else 0,
                topics=Counter(w["topic"] for w in words if choices[w["id"]]))


def gates(report):
    h = report["history"]["current"]
    return dict(
        complete_history=sum(h.values()) == 37 and not h.get("unavailable"),
        known_negatives=h.get("true_reject", 0) == 27 and not h.get("false_accept"),
        retained_positives=h.get("true_accept", 0) >= 8,
        eight_audited_pairs_each=all(
            report[f"fresh{n}"]["audited_adjustable"] == 8
            and report[f"fresh{n}"]["automated"]["stories"] == 8 for n in (1, 2)),
        within_caps=all(
            0 < report[name]["cost"]["calls"] <= LIMITS[phase][0]
            and report[name]["cost"]["budgeted_tokens"] <= LIMITS[phase][1]
            for phase, name in (("archive", "history"), ("fresh1", "fresh1"), ("fresh2", "fresh2"))))


def main():
    labels = load(OUT/"fresh_audit.json")
    report = dict(casing=normalized_pools(), history=archive(), fresh1=fresh(1,labels), fresh2=fresh(2,labels))
    requests = ledger(RUN)
    for phase, name in (("archive","history"), ("fresh1","fresh1"), ("fresh2","fresh2")):
        report[name]["cost"] = totals([r for r in requests if r["phase"]==phase])
    report["total_cost"] = totals(requests)
    report["gates"] = gates(report)
    report["qualified"] = all(report["gates"].values())
    save(OUT/"usage.json", [{field:r.get(field) for field in ("signature","phase","kind","error",
        "prompt_tokens","completion_tokens","reasoning_tokens","total_tokens","seconds")} for r in requests])
    text = json.dumps(report,indent=2)
    (OUT/"summary.json").write_text(text+"\n",encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
