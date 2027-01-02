"""Read locked forecasts and separate post-lock inspection. No ranking or replacement."""
from collections import Counter

from .evidence_report import OUT, fingerprint, game, load, lock, normalization, span


def inspect(pools, articles):
    audit = load(OUT/"inspection.json")
    sources = {str(a.source.url): i for i, a in enumerate(articles, 1)}
    keys = sorted({(sources[r["source"]], r["answer"], style, clue)
                   for p in pools.values() for g in p["layouts"] for k, r in g["rows"].items()
                   for style, clue in g["variants"][k].items()})
    if (len(keys) != audit["reviewed"] or fingerprint(keys) != audit["wordings"]
            or fingerprint(load(OUT/"archive.json")) != audit["archive"]):
        raise ValueError("Review does not cover this wording set")
    rows = []
    for i, (n, answer, style, text) in enumerate(keys):
        reason = audit["failures"].get(str(i))
        rows.append(dict(id=i, source=str(articles[n-1].source.url), article=n, answer=answer,
                         style=style, clue=text, status="FAIL" if reason else "PASS", reason=reason))
    return rows


def summary(records, grids):
    ids = {r["grid"] for r in records}
    layouts = [g for g in grids if g["id"] in ids]
    return dict(grids=len(ids), assignments=len(records),
                adjustable=Counter(g["adjustable"] for g in layouts),
                headline=Counter(g["headline"] for g in layouts),
                available={p:Counter(g["readers"][p] for g in layouts) for p in game.LIMITS},
                solves={p:span(r["readers"][p]["expected_score"] for r in records) for p in game.LIMITS},
                penalty=span(r["objective"][0] for r in records))


def assess(plan, frozen, synthetic, audit):
    if not fingerprint(plan["layouts"]) == plan["pool"] == frozen["pool"] == synthetic["pool"]:
        raise ValueError("Mismatched pools")
    def choices(arm):
        return Counter((r["grid"], fingerprint(r["styles"])) for r in arm["ranked"])
    if choices(frozen) != choices(synthetic):
        raise ValueError("Different actions offered")
    lookup = {(r["source"], r["answer"], r["style"], r["clue"]):r["id"] for r in audit}
    issues, details, offered = {}, {}, []
    for g in plan["layouts"]:
        refs = {k:{s:lookup[row["source"], row["answer"], s, text]
                   for s, text in g["variants"][k].items()} for k, row in g["rows"].items()}
        ids = [i for pair in refs.values() for i in pair.values()]
        offered.extend(ids)
        bad = [(k, s) for k, pair in refs.items() for s, i in pair.items() if audit[i]["reason"]]
        issues[g["id"]] = bad
        details[g["id"]] = dict(refs=refs, failed=[refs[k][s] for k, s in bad],
                                valid_entries=sum(any(not audit[i]["reason"] for i in pair.values())
                                                  for pair in refs.values()))

    def passes(r):
        return not any(r["styles"][k] == s for k, s in issues[r["grid"]])
    records, grids = frozen["ranked"], frozen["grids"]
    masks = [r for r in records if set(r["styles"].values()) == {"direct"}]
    return dict(details=details, distinct=len(set(offered)), passed=sum(not audit[i]["reason"] for i in set(offered)),
                occurrences=len(offered), passed_occurrences=sum(not audit[i]["reason"] for i in offered),
                masks=summary(masks, grids), nominal=summary(records, grids),
                cleared=summary([r for r in records if passes(r)], grids),
                all_variants_clear=sum(not bad for bad in issues.values()),
                max_style_range={p:max((g["ranges"][p][1]-g["ranges"][p][0] for g in grids), default=None)
                                 for p in game.LIMITS},
                selections={name:dict(grid=arm["ranked"][0]["grid"], passed=passes(arm["ranked"][0]))
                            if arm["ranked"] else None for name, arm in (("prior",frozen),("synthetic",synthetic))})


def main():
    pools = load(OUT/"pools.json")
    frozen, synthetic = load(OUT/"frozen.json"), load(OUT/"synthetic.json")
    audit = inspect(pools, normalization.articles())
    lock("audit.json", audit)
    results = {}
    for name, plan in pools.items():
        result = assess(plan, frozen[name], synthetic[name], audit)
        results[name] = result
        valid = result["all_variants_clear"]
        expected = len(plan["layouts"])
        print("PASS" if valid == expected and valid else "FAIL", name,
              "expected every offered grid to pass inspection,", valid, "of", expected, "passed")
    lock("assessment.json", results)


if __name__ == "__main__":
    main()
