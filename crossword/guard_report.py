"""Offline qualification replay. No provider construction, puzzle play or parameter updates."""
import csv
import json
from collections import Counter
from itertools import product

import check_puzzle

from . import facts, safeguards
from .budget import Stop, charge, check, ledger, load
from .intervention import reviewed_groups
from .news import DEV_DAY
from .normalization import ARCHIVE, OUT as PREVIOUS, RUN, STYLES, articles, normalize
from .storage import ROOT, fingerprint, local

OUT = ROOT / "results/guarded"
CAPS = {"history": (2,10000), "fresh1": (8,16000), "fresh2": (8,16000)}
PROTECTED = (80,160000)


def write(name, data):
    local(OUT/name).write_text(json.dumps(data, indent=2, ensure_ascii=False)+"\n",encoding="utf-8")


def label(accepted, good):
    return ("true_" if accepted==good else "false_")+("accept" if accepted else "reject")


def historical():
    pairs = {(g["review_id"],p["answer"]):(a,p) for a,g in reviewed_groups() for p in g["pairs"]}
    rows = []
    for old in load(PREVIOUS/"history.json"):
        article, pair = pairs.pop((old["review_id"],old["answer"]))
        # Original history was reviewed against the whole article, not the fresh generator's two IDs.
        support = "\n".join(s[2] for s in facts.sentences(article).values())
        checks = {s:safeguards.assess(pair["answer"],pair[s],support,old[s]) for s in STYLES}
        usable = [s for s,r in checks.items() if r["status"]=="pass"]
        complete = all(v["status"]!="unavailable" for v in checks.values())
        result = label(len(usable)==2,pair["accepted"]) if complete else "unavailable"
        rows.append(dict(review_id=old["review_id"], answer=pair["answer"], batch=old["batch"],
                         source=str(article.source.url), checks=checks, retained=usable, before=old["status"],
                         expected=pair["accepted"], result=result))
    if pairs or len(rows)!=37:
        raise ValueError("Historical coverage changed")
    write("history.json",rows)
    return dict(before=Counter(r["before"] for r in rows), after=Counter(r["result"] for r in rows),
                missing_positives=sum(r["expected"] and r["result"]=="unavailable" for r in rows),
                retained=Counter(len(r["retained"]) for r in rows))


def legacy_builds(corpus):
    """Original 4a only had pair verdicts. Never interpret one as two independent verdicts."""
    sources = {str(a.source.url):a for a in corpus}
    reference = load(ARCHIVE/"source_audit.json")
    report = []
    for n in (1,2):
        for i,r in enumerate(load(ARCHIVE/f"build{n}.json")["candidates"],1):
            item = dict(ref=f"{n}.{i}",answer=r["answer"], upstream=r["status"])
            report.append(item)
            article = sources[r["source"]]
            try:
                answer = normalize(r["answer"])
            except ValueError:
                item.update(result="invalid_word")
                continue
            index = facts.sentences(article)
            support = "\n".join(index[k][2] for k in r["facts"] if k in index)
            flags = {s:safeguards.reasons(answer,r[s],support,{}) for s in STYLES}
            item["reasons"] = flags
            if r["status"] in ("approved","semantic"):
                ok = r["status"]=="approved" and not any(flags.values())
                original = reference[r["key"]]["decision"]=="pass"
                item.update(before=label(r["status"]=="approved",original),result=label(ok,original))
            else:
                item.update(result=r["status"])
    write("legacy.json",report)
    judged = [v for v in report if "before" in v]
    return dict(raw=len(report), before=Counter(r["before"] for r in judged),
                after=Counter(r["result"] for r in judged), all_status=Counter(r["result"] for r in report))


def validate_assignments(data, choices, sources):
    """Use empty play fixtures only to exercise the unchanged checker on each possible grid."""
    count = 0
    for selected in product(*[list(v.values()) for v in choices.values()]):
        words = []
        for k,clue in zip(choices,selected,strict=True):
            row = data["rows"][k]
            if any(safeguards.contains(clue,r["answer"]) for r in data["rows"].values()):
                raise ValueError("Grid answer exposed")
            words.append(dict(id=k,clue=clue,answer=row["answer"],topic=row["topic"],
                              direction="down" if row["down"] else "across",row=row["row"],col=row["col"],
                              source=sources[row["source"]].source.model_dump(mode="json")))
        errors = check_puzzle.check(dict(grid=data["grid"],puzzle_id="offline-layout",
            news_date=DEV_DAY.isoformat(), words=words, plays=[
                dict(persona=p,attempts=[],gave_up=False,words_solved=0) for p in check_puzzle.LIMIT]))
        if errors:
            raise ValueError(errors)
        count += 1
    return count


def fresh(n,corpus):
    data = load(PREVIOUS/f"fresh{n}.json")
    sources = {str(a.source.url):a for a in corpus}
    # Complete the automatic path before loading either source audit.
    result = safeguards.finish_reviewed(data["rows"],corpus,options=None)
    choices = result["choices"]
    trace = result["trace"]
    assignments = validate_assignments(data,choices,sources)
    original = load(PREVIOUS/"fresh_audit.json")
    with (ROOT/"results/offline4/source_review.csv").open(encoding="utf-8") as f:
        mask_labels = {r["id"]:r for r in csv.DictReader(f)}
    before, after, masks, stages = Counter(),Counter(),Counter(),Counter()
    coverage, pair_count = 0,0
    for k,record in trace.items():
        row = data["rows"][k]
        good = 0
        for stage in ("original","variants"):
            for s,v in record[stage].items():
                stages[stage+"_"+v["upstream"]] += 1
                if stage!="variants" or v["upstream"] not in ("pass","reject"):
                    continue
                audit = original[f"{n}.{k}.{stage}.{s}"]
                if audit["answer"] != row["answer"]:
                    raise ValueError("Changed reference")
                valid = audit["code"]=="pass"
                before[label(v["upstream"]=="pass",valid)] += 1
                after[label(v["status"]=="pass",valid)] += 1
                good += valid and v["status"]=="pass"
        if record["origin"]=="mask":
            proposal = {k:v for k,v in record["fallback"].items() if k!="status"}
            sig = fingerprint([row["source"],row["answer"],proposal])[:7]
            audit = mask_labels.get(sig)
            status = audit["judgment"] if audit and audit["answer"]==row["answer"] else "unavailable"
            masks[status] += 1
            good += status=="pass"
        coverage += good>0
        pair_count += good==2
    summary = dict(stages=stages, before=before, after=after,masks=masks,
                   origin=Counter(r["origin"] for r in trace.values()),
                   generated=sum(len(choices[k]) for k,v in trace.items() if v["origin"]=="generated"),
                   coverage=sum(bool(v) for v in choices.values()),
                   adjustable=sum(len(v)==2 for v in choices.values()), fixed=sum(len(v)==1 for v in choices.values()),
                   assignments_checked=assignments, audited_entries=coverage, audited_pairs=pair_count)
    write(f"fresh{n}.json",dict(summary=summary, choices=choices, trace=trace,grid=data["grid"],
                               sources={k:r["source"] for k,r in data["rows"].items()}))
    return summary


def allowance(phase, records, reserve, *, calls_left, tokens_left):
    """Qualification-only ledger, actual total room including protected training capacity."""
    try:
        check(records,phase,reserve,CAPS,protected=PROTECTED)
    except Stop:
        return False
    return reserve>0 and calls_left>PROTECTED[0] and tokens_left>=PROTECTED[1]+reserve


def budget_replay():
    records, peak = [],Counter()
    for r in ledger(RUN):
        phase = "history" if r["phase"]=="archive" else r["phase"]
        if phase=="history" and sum(x["phase"]==phase for x in records)>=2:
            continue
        used = sum(map(charge,records))
        reserved = sum(charge(x) for x in records if x["phase"]==phase)+r["reserve"]
        peak[phase] = max(peak[phase],reserved)
        if not allowance(phase,records,r["reserve"],calls_left=100-len(records),tokens_left=200000-used):
            raise ValueError("Recorded request would exceed the qualification budget")
        records.append(dict(phase=phase,total_tokens=charge(r)))
    return dict(projected_calls=len(records),projected_tokens=sum(map(charge,records)),
                peak_phase_reservation=peak, calls=Counter(x["phase"] for x in records),
                phase_tokens={k:sum(charge(r) for r in records if r["phase"]==k) for k in CAPS})


def main():
    corpus = articles()
    if any(a.source.published_date!=DEV_DAY for a in corpus):
        raise ValueError("Development-only replay")
    h = historical()
    builds = [fresh(n,corpus) for n in (1,2)]
    counts = h["after"]
    gates = dict(complete_history=not counts["unavailable"], all_negatives_rejected=counts["true_reject"]==27,
                 positive_retention=counts["true_accept"]>=8,
                 both_eight_pair_layouts=all(g["audited_pairs"]==8 and g["assignments_checked"]==256 for g in builds))
    summary = dict(history=h, legacy=legacy_builds(corpus), fresh=builds, budget=budget_replay(),
                   gates=gates, qualified=all(gates.values()))
    write("summary.json",summary)
    print(json.dumps(summary,indent=2))


if __name__ == "__main__":
    main()
