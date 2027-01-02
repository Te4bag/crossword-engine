"""January 2 development qualification only. No player, news downloads or updates."""
import argparse
import csv
from collections import Counter
from datetime import datetime
from itertools import combinations
from statistics import fmean, median

from . import budget, clue_review, facts, guard_report, learning, normalization, optimizer, safeguards
from . import development, game, grid, inference, local_pool, repair41
from .audit4 import SEEDS, history_groups
from .budget import charge, ledger, load
from .contracts import IST, Word
from .normalization import STYLES
from .news import DEV_DAY
from .storage import ROOT, RUNS, fingerprint, save

RUN = RUNS / "jan2"
OUT = ROOT / "results/jan2"
FORMAT = ("\nRequired format for EVERY id: rival and exclusion must be nonempty strings. "
          "If no rival exists, write the literal string NONE in rival. Never write an empty string. "
          "Use UNRESOLVED in exclusion if unresolved.")


def limits(records):
    history = sum(charge(r) for r in records if r["phase"] == "history")
    first = min(16000, 25000 - history)
    second = min(16000, 40000 - history - first)
    return dict(history=(2, 10000), fresh1=(8, first), fresh2=(8, second))


def check_balance(records):
    if any(r.get("error") for r in records):
        raise budget.Stop("infrastructure", "Earlier failed or pending call. No retry.")
    if records:
        last = records[-1]["limits"]
        if last.get("rpd") != 100 or last.get("tpm") != 8000 or "requests_left" not in last:
            raise budget.Stop("budget", "Missing or changed provider limits")
        if last["requests_left"] <= 80:
            raise budget.Stop("budget", "Training request reserve reached")


class Client(budget.Client):
    def __init__(self, phase, live):
        super().__init__(phase, live, directory=RUN, limits=limits(ledger(RUN)),
                         previous=list, protected=guard_report.PROTECTED)

    def ask(self, kind, request):
        prompt, schema = request
        if kind == "review":
            prompt = [dict(prompt[0], content=prompt[0]["content"] + FORMAT), *prompt[1:]]
        if self.live:
            if datetime.now(IST).date().isoformat() != "2027-01-02":
                raise ValueError("Outside qualification day")
            check_balance(ledger(RUN))
        return super().ask(kind, (prompt, schema))


def missing_groups():
    batches, reference = history_groups()
    prior = load(guard_report.OUT / "history.json")
    missing = {(r["review_id"], r["answer"]) for r in prior if r["result"] == "unavailable"}
    groups = {}
    for i, batch in enumerate(batches, 1):
        subset = {}
        for n, p in enumerate(batch):
            key = reference[p.key]["review_id"], p.entry.answer
            if key in missing:
                subset[str(n)] = (key, p.entry.candidate)
        if subset:
            groups[i] = subset
    if len(prior) != 37 or len(missing) != 8 or {i:len(g) for i,g in groups.items()} != {1:3, 2:5}:
        raise ValueError("Unexpected historical coverage")
    return prior, groups


def history(live):
    # This historical result predates the standalone safeguard. Replaying it
    # through newer rules belongs in standalone_report, never in this snapshot.
    if (OUT / "history.json").exists():
        original = load(OUT / "history.json")
        print("Archived", "PASS" if original["passed"] else "FAIL", original["counts"])
        return original["passed"]
    if (OUT / "standalone.json").exists():
        raise ValueError("Missing original historical record. Restore the archived snapshot.")
    prior, groups = missing_groups()
    api = Client("history", live)
    outcomes = {}
    for i, group in groups.items():
        items = [(n+s[0], c.article, c.answer, getattr(c, s))
                 for n, (_, c) in group.items() for s in STYLES]
        reply = clue_review.judge(api, items)
        incomplete = False
        for n, (key, c) in group.items():
            support = "\n".join(x[2] for x in facts.sentences(c.article).values())
            verdicts = {s:reply[n+s[0]] for s in STYLES}
            checks = {s:safeguards.assess(c.answer, getattr(c,s), support, verdicts[s]) for s in STYLES}
            kept = [s for s in STYLES if checks[s]["status"] == "pass"]
            complete = all(v["status"] != "unavailable" for v in checks.values())
            outcomes[key] = dict(checks=checks, retained=kept, verdicts=verdicts, complete=complete)
            incomplete |= not complete
        if incomplete:
            break
    for row in prior:
        key = row["review_id"], row["answer"]
        if key in outcomes:
            row.update(outcomes[key])
            if row["complete"]:
                row["result"] = guard_report.label(len(row["retained"]) == 2, row["expected"])
    counts = Counter(r["result"] for r in prior)
    passed = counts["true_reject"] == 27 and counts["true_accept"] >= 8 and not counts["unavailable"]
    result = dict(rows=prior, counts=counts, passed=passed, reused=29)
    save(OUT / "history.json", result)
    print("PASS" if passed else "FAIL", "expected 37 complete, 27 true rejects, >=8 true accepts.",
          "Actual", dict(counts), flush=True)
    return passed


def usage():
    records = ledger(RUN)
    fields = ("phase", "kind", "signature", "started", "reserve", "total_tokens", "prompt_tokens",
              "completion_tokens", "reasoning_tokens", "limits", "error")
    data = dict(requests=len(records), charged=sum(map(charge, records)),
                calls=[{k:r.get(k) for k in fields} for r in records])
    save(OUT / "usage.json", data)
    print("Qualification usage", data["requests"], data["charged"])


def difficulty(data, corpus, seed):
    """Use only the build's own article slice for each permitted reader pack."""
    choices = data["choices"]
    sources = {str(a.source.url):a for a in corpus}
    adjustable = [data["rows"][k]["answer"] for k,v in choices.items() if len(v) == 2]
    holes = [data["rows"][k]["answer"] for k,v in choices.items() if not v]
    count = guard_report.validate_assignments(data, choices, sources)
    if count != (0 if holes else 2 ** len(adjustable)):
        raise ValueError("Validator coverage mismatch")
    summary = dict(adjustable=adjustable, holes=holes, assignments=count,
                   fixed=sum(len(v)==1 for v in choices.values()))
    if holes:
        return dict(summary=summary, ranks=[])
    words = [Word(id=k, answer=r["answer"], clue=next(iter(choices[k].values())),
                  topic=r["topic"], direction="down" if r["down"] else "across",
                  row=r["row"], col=r["col"], source=sources[r["source"]].source)
             for k,r in data["rows"].items()]
    ranks = optimizer.rank(words, corpus, choices, learning.prior(), seed)
    if len(ranks) != count:
        raise ValueError("Assignment coverage mismatch")

    def span(values):
        values = list(values)
        return [min(values), max(values)]

    summary["readers"] = {
        p:{metric:span(r["readers"][p][metric] for r in ranks)
           for metric in ("expected_score", "distance", "hit", "give_up")}
        for p in ranks[0]["readers"]}
    summary["worst_distance"] = span(r["objective"][0] for r in ranks)
    summary["mean_distance"] = span(r["objective"][1] for r in ranks)
    summary["mean_hit"] = span(-r["objective"][2] for r in ranks)
    summary["available"] = {p:sum(learning.access(w,corpus,p)["available"] for w in words)
                            for p in ranks[0]["readers"]}
    return dict(summary=summary, ranks=ranks)


def generation_ids(options):
    provider, model, defaults = development.ROLES["creator"]
    keys = list(options)
    signatures = []
    for offset in (0,4):
        tasks = {k:(options[k], STYLES, None) for k in keys[offset:offset+4]}
        prompt, schema = repair41.make_prompt(tasks)
        opts = dict(defaults, response_format=schema)
        signatures.append(fingerprint([provider, model, prompt, opts, inference.TEMPERATURE, 1600]))
    return signatures


def select_layout(corpus, seed, excluded):
    pool = local_pool.shortlist(corpus)
    skipped = []

    def eligible(layout):
        # Translation to the center of the board preserves numbering and prompts.
        options = {k:p.entry for k,p in grid.render(layout)[1].items()}
        ids = generation_ids(options)
        duplicates = [sig for sig in ids if sig in excluded]
        if duplicates:
            skipped.append(dict(answers=[o.answer for o in options.values()], requests=ids,
                                duplicates=duplicates))
        return not duplicates

    layout = grid.arrange(pool, seed, max_nodes=35000, eligible=eligible)
    board, numbered = grid.render(layout)
    options = {k:p.entry for k,p in numbered.items()}
    rows = {k:dict(source=o.story, answer=o.answer, kind=o.kind, topic=o.article.topic,
                   ids=list(o.ids), evidence=o.evidence, row=numbered[k].row+1, col=numbered[k].col+1,
                   down=numbered[k].down, variants={}, original={}) for k,o in options.items()}
    for k,o in options.items():
        safeguards.evidence(o.article, rows[k])
    if len({o.story for o in options.values()}) != 8 or len({o.answer for o in options.values()}) != 8:
        raise ValueError("Expected eight sources and distinct answers")
    data = dict(seed=seed, grid=list(board), rows=rows, order=list(options), requests=generation_ids(options),
                skipped=skipped, pool=len(pool), articles=len(corpus),
                corpus=fingerprint([a.model_dump(mode="json") for a in corpus]),
                topics=Counter(o.article.topic for o in options.values()),
                cross_mentions={k:[v.answer for v in options.values() if v.answer != o.answer
                                   and safeguards.contains(" ".join(o.evidence),v.answer)]
                                for k,o in options.items()})
    fixture = {k:{"direct":"Layout validation only."} for k in rows}
    guard_report.validate_assignments(data, fixture, {o.story:o.article for o in options.values()})
    return data, options


def lock_layouts():
    corpus = normalization.articles()
    if len(corpus) != 29 or any(a.source.published_date != DEV_DAY for a in corpus):
        raise ValueError("Unexpected development snapshot")
    excluded = {r["signature"] for directory in (budget.RUN, normalization.RUN)
                for r in ledger(directory) if r["kind"] == "generate"}
    plans = []
    for group, seed in zip((corpus[:11], corpus[11:]), SEEDS, strict=True):
        data, options = select_layout(group, seed, excluded)
        excluded.update(data["requests"])
        plans.append((data, options, group))
        print("Seed", seed, "skipped", len(data["skipped"]), "valid layout", data["grid"])
    lock = dict(layouts=[p[0] for p in plans], generator=repair41.PROMPT,
                reviewer=clue_review.PROMPT+FORMAT, model=development.CREATOR, max_nodes=35000)
    path = OUT / "layouts.json"
    if path.exists():
        if load(path) != lock:
            raise ValueError("Locked configuration changed")
    else:
        save(path, lock)
    return plans


def conditional_ranges(scores, adjustable):
    """Vary every subset of the given size while holding the remaining styles fixed."""
    if len(scores) != 256 or any(len(k) != 8 or set(k) - set("DI") for k in scores):
        raise ValueError("Expected the entire eight-entry assignment table")
    spans = []
    for indices in combinations(range(8), adjustable):
        groups = {}
        for styles, value in scores.items():
            fixed = "".join(s for i,s in enumerate(styles) if i not in indices)
            groups.setdefault(fixed, []).append(value)
        spans.extend(max(g)-min(g) for g in groups.values())
    return dict(groups=len(spans), minimum=min(spans), mean=fmean(spans), median=median(spans),
                maximum=max(spans), zero=sum(s == 0 for s in spans))


def control():
    """Summarize saved predictions and matched outcomes without fitting or changing weights."""
    path = ROOT / "results/offline4/assignments.csv"
    with path.open(encoding="utf-8", newline="") as stream:
        rows = [r for r in csv.DictReader(stream) if r["model"] == "availability"]
    results = {}
    for mode in ("sequential", "fixed", "observed"):
        results[mode] = {}
        for persona in game.LIMITS:
            scores = {r["styles"]:float(r[f"{mode}_{persona}"]) for r in rows}
            results[mode][persona] = {n:conditional_ranges(scores,n) for n in (1,2,8)}
    same_state = {}
    for f in (0, 0.25, 0.5, 1):
        row = dict(available=True, fraction=f)
        probs = [learning.predict(learning.prior(), dict(row,direct=d)) for d in (False,True)]
        same_state[str(f)] = dict(indirect=probs[0], direct=probs[1], difference=probs[1]-probs[0])
    save(OUT / "control.json", dict(ranges=results, available_at_fraction=same_state))
    for name, result in results.items():
        for p,r in result.items():
            print(name, p, "two adjustable", r[2], "eight", r[8]["mean"])


def preflight():
    corpus = normalization.articles()
    if len(corpus) != 29 or any(a.source.published_date != DEV_DAY for a in corpus):
        raise ValueError("Unexpected development snapshot")
    _, groups = missing_groups()
    records = ledger(normalization.RUN)
    archived = {r["signature"] for r in records if r["kind"] == "generate"}
    info = dict(missing={i:len(g) for i,g in groups.items()}, archived=[])
    for i, seed in enumerate(SEEDS, 1):
        options, rows, layout = repair41.prepare(i)
        ids = generation_ids(options)
        matches = len(set(ids) & archived)
        if matches != 2:
            raise ValueError("Prior generation identity changed")
        snapshot = load(guard_report.OUT / f"fresh{i}.json")
        if layout["grid"] != snapshot["grid"]:
            raise ValueError("Previous layout changed")
        data = dict(layout, rows=rows, choices=snapshot["choices"])
        result = difficulty(data, corpus[:11] if i == 1 else corpus[11:], seed)
        info["archived"].append(dict(seed=seed, duplicate_requests=matches, **result))
        print("Archive", i, "exact request duplicates", matches, result["summary"])
    save(OUT / "preflight.json", info)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("phase", choices=["preflight", "history", "layouts", "control"])
    parser.add_argument("--live", action="store_true")
    args = parser.parse_args()
    if args.phase == "preflight":
        preflight()
    elif args.phase == "layouts":
        lock_layouts()
    elif args.phase == "control":
        control()
    else:
        try:
            history(args.live)
        finally:
            usage()
