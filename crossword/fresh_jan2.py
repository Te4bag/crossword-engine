"""Seven-request qualification on the two immutable development layouts."""
import argparse
import json
from collections import Counter
from copy import deepcopy
from datetime import datetime

from . import budget, clue_review, jan2, repair41, safeguards
from .budget import charge, ledger, load
from .contracts import IST
from .normalization import STYLES
from .storage import RUNS, fingerprint, save

RUN = RUNS / "jan2fresh"
OUT = jan2.OUT
CAPS = {"fresh1":(2,16000), "fresh2":(2,16000), "joint":(3,24000)}


def history_bills():
    history = ledger(jan2.RUN)
    if len(history) != 2 or sum(map(charge,history)) != 5276:
        raise ValueError("Unexpected history ledger")
    return history


def request_size(request):
    return len(json.dumps(request, ensure_ascii=False).encode())


class Client(budget.Client):
    def __init__(self, phase, live):
        super().__init__(phase, live, directory=RUN, previous=history_bills, limits=CAPS,
                         protected=jan2.guard_report.PROTECTED)

    def ask(self, kind, request):
        if self.live:
            records = ledger(RUN)
            if datetime.now(IST).date().isoformat() != "2027-01-02" or len(records) >= 7:
                raise budget.Stop("budget", "Outside qualification window or seven-call limit")
            jan2.check_balance(history_bills() + records)
            reserve = (2100 if kind == "review" else 1900) + (request_size(request)+1)//2
            if sum(map(charge,records)) + reserve > 32000:
                raise budget.Stop("budget", "Combined development phase cap")
        return super().ask(kind, request)


def immutable(path, data):
    if path.exists():
        if load(path) != json.loads(json.dumps(data)):
            raise ValueError(f"Locked artifact changed: {path.name}")
    else:
        save(path, data)


def generate(live):
    plans = jan2.lock_layouts()
    signatures = [sig for data,_,_ in plans for sig in data["requests"]]
    if len(set(signatures)) != 4:
        raise ValueError("Expected four distinct requests")
    for i,(data,options,_) in enumerate(plans,1):
        path = RUN / f"generated{i}.json"
        rows = deepcopy(data["rows"])
        if data["requests"] != jan2.generation_ids(options):
            raise ValueError("Generation differs from lock")
        for start in (0,4):
            tasks = {k:(options[k], STYLES, None) for k in data["order"][start:start+4]}
            expected = data["requests"][start//4]
            api = Client(f"fresh{i}", live and not (RUN / "calls" / f"{expected}.json").exists())
            repair41.generate(api, tasks, rows)
            if not (RUN / "calls" / f"{expected}.json").exists():
                raise ValueError("Generation unavailable, check ledger and reserve")
        immutable(path, dict(lock=fingerprint(data), rows=rows))
    actual = [r["signature"] for r in ledger(RUN) if r["kind"]=="generate"]
    if actual != signatures:
        raise ValueError("Missing or unexpected generations")
    print("PASS four distinct locked generation requests recorded")


def prepare_review(plans):
    """Definitive local exclusions cannot be rescued by judge approval."""
    builds, groups = [], []
    for i,(data, options, _) in enumerate(plans,1):
        generated = load(RUN / f"generated{i}.json")
        if generated["lock"] != fingerprint(data):
            raise ValueError("Wrong generation lock")
        rows = generated["rows"]
        builds.append(rows)
        answers = [o.answer for o in options.values()]
        for k in data["order"]:
            row = rows[k]
            article = options[k].article
            support = safeguards.evidence(article, row)
            group = []
            for style in STYLES:
                v = row["variants"][style]
                if v["status"] != "pending":
                    continue
                reasons = safeguards.assess(row["answer"],v["text"],support,v,answers)["reasons"]
                if reasons:
                    v.update(status="reject", local_exclusion=reasons)
                else:
                    group.append((str(i)+k+style[0], article, row["answer"], v["text"]))
            if group:
                groups.append(group)
    # Keep siblings together. Pack whole reports by byte size with stable ties.
    bins = [[] for _ in range(3)]
    def size(group):
        return request_size(clue_review.request(group))
    for group in sorted(groups, key=size, reverse=True):
        min(bins, key=size).extend(group)
    return builds, [b for b in bins if b]


def review_request(batch):
    messages, schema = clue_review.request(batch)
    messages[0]["content"] += jan2.FORMAT
    return messages, schema


def review(live):
    plans = jan2.lock_layouts()
    records = ledger(RUN)
    if [r["signature"] for r in records if r["kind"]=="generate"] != [
            sig for data,_,_ in plans for sig in data["requests"]]:
        raise ValueError("Missing locked fresh generation")
    builds, batches = prepare_review(plans)
    manifest = [dict(keys=[item[0] for item in b], fingerprint=fingerprint(review_request(b)),
                     reserve=2100+(request_size(review_request(b))+1)//2) for b in batches]
    if any(m["reserve"] > 8000 for m in manifest):
        raise ValueError("Full-source review exceeds minute budget")
    immutable(RUN / "review_batches.json", manifest)
    for j,batch in enumerate(batches):
        # Each build pays its own generation plus half the joint review cost.
        records = ledger(RUN)
        joint = [r for r in records if r["kind"]=="review"]
        cached = j < len(joint)
        if not cached:
            total = sum(map(charge,joint)) + manifest[j]["reserve"]
            for phase in ("fresh1","fresh2"):
                used = sum(charge(r) for r in records if r["phase"]==phase)
                if used + (total+1)//2 > 16000:
                    raise budget.Stop("budget", "Per-build limit with shared review")
        api = Client("joint", live and not cached)
        response = api.ask("review", review_request(batch))
        if not isinstance(response,dict) or set(response)!=set(manifest[j]["keys"]):
            raise budget.Stop("malformed","Unexpected review keys")
        for name, article, answer, clue in batch:
            v = builds[int(name[0])-1][name[1:-1]]["variants"][
                "direct" if name[-1]=="d" else "indirect"]
            v.update(clue_review.classify(response[name],article,answer,clue))
    results = []
    for rows,(layout,_,corpus) in zip(builds, plans, strict=True):
        guarded = safeguards.screen_grid(rows, corpus)
        result = dict(grid=layout["grid"], rows=rows, **guarded)
        stats = jan2.difficulty(result, corpus, layout["seed"])
        stats["summary"]["origins"] = Counter(t["origin"] for t in guarded["trace"].values())
        results.append(dict(**result, **stats))
    immutable(OUT / "fresh.json", dict(review=manifest, builds=results))
    for i,result in enumerate(results,1):
        print("Locked", i, result["summary"])


def usage():
    records = history_bills()+ledger(RUN)
    public = [{k:v for k,v in r.items() if k!="text"} for r in records]
    save(OUT / "combined_usage.json", dict(calls=public, requests=len(records),
                                           charged=sum(map(charge,records))))
    print("Qualification total incl history", len(records), sum(map(charge,records)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("phase", choices=["generate", "review"])
    parser.add_argument("--live", action="store_true")
    args = parser.parse_args()
    try:
        (generate if args.phase == "generate" else review)(args.live)
    finally:
        usage()
