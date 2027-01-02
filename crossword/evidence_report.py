"""One development-only pool lock. No live paths, fitting or official journal writes."""
from collections import Counter
import json

from . import evidence_archive, evidence_pool, game, guard_report, learning, normalization, optimizer
from .budget import load
from .contracts import Word
from .news import DEV_DAY
from .storage import ROOT, fingerprint, save

OUT = ROOT/"results/evidence"
SEED = 16122026


def offer(layout, additions):
    answers = {r["answer"] for r in layout["rows"].values()}
    variants = {}
    for k,r in layout["rows"].items():
        # The model can distinguish only one direct and one indirect style.
        # Keep all valid extras in the catalog. Never count a second direct style.
        variants[k] = {"direct":r["mask"]["clue"]}
        for v in additions.get(r["ref"],[]):
            if evidence_pool.safe_for_grid(v["clue"], answers):
                variants[k].setdefault(v["style"],v["clue"])
    return variants


def create(corpus, additions, seed):
    catalog, excluded = evidence_pool.candidates(corpus)
    layouts, searches = evidence_pool.shared_grids(corpus,catalog,seed,additions)
    articles = {str(a.source.url):a for a in corpus}
    for g in layouts:
        variants = offer(g,additions)
        g["variants"]=variants
        g["assignments"]=guard_report.validate_assignments(g, variants, articles)
        for r in g["rows"].values():
            m = r["mask"]
            article = articles[r["source"]]
            source = article.body[m["start"]:m["end"]]
            target = article.source.title if m["anchor"]=="headline_blank" else source
            if (m["clue"].count("____")!=1 or m["clue"].replace("____",m["fill"])!=target
                    or r["answer"]!=m["fill"].upper() or not evidence_pool.safeguards.contains(source,r["answer"])):
                raise ValueError("Invalid evidence or answer")
    return dict(seed=seed, articles=len(corpus), corpus=fingerprint([a.model_dump(mode="json") for a in corpus]),
                sources=len({r["source"] for r in catalog.values()}), candidates=len(catalog),
                by_topic=Counter(r["topic"] for r in catalog.values()),
                mask_count=sum(len(r["masks"]) for r in catalog.values()),
                optional=Counter(v["style"] for ref in catalog for v in additions.get(ref,[])),
                excluded=excluded, searches=searches, layouts=layouts, pool=fingerprint(layouts)),catalog


def span(values):
    numbers=list(values)
    return [min(numbers),max(numbers)] if numbers else None


def score(plan, corpus, weights):
    """Score a locked pool under one parameter vector. No access to source-audit labels."""
    if fingerprint(plan["layouts"])!=plan["pool"]:
        raise ValueError("Changed shared pool")
    if plan["corpus"] != fingerprint([a.model_dump(mode="json") for a in corpus]):
        raise ValueError("Changed reading pack")
    articles={str(a.source.url):a for a in corpus}
    records, grids = [],[]
    for g in plan["layouts"]:
        variants=g["variants"]
        words=[Word(id=k, row=r["row"], col=r["col"], direction="down" if r["down"] else "across",
                    answer=r["answer"], clue=variants[k]["direct"], topic=r["topic"],
                    source=articles[r["source"]].source) for k,r in g["rows"].items()]
        ranked=optimizer.rank(words,corpus,variants,weights,SEED)
        if len(ranked)!=g["assignments"]:
            raise ValueError("Incomplete checker coverage")
        adjustable=sum(len(v)==2 for v in variants.values())
        access={p:[learning.access(w,corpus,p) for w in words] for p in game.LIMITS}
        readers={p:sum(v["available"] for v in x) for p,x in access.items()}
        headline=sum(v["headline_visible"] for v in next(iter(access.values())))
        for result in ranked:
            records.append(dict(grid=g["id"],adjustable=adjustable,**result))
        grids.append(dict(id=g["id"], readers=readers, headline=headline, adjustable=adjustable,
                          assignments=len(ranked), ranges={p:span(r["readers"][p]["expected_score"]
                          for r in ranked) for p in game.LIMITS}))
    # The same objective as optimizer.rank, then more adjustable entries, then
    # stable seeded CSP order and the existing within-grid seeded tie order.
    records.sort(key=lambda r:(tuple(round(x,12) for x in r["objective"]),-r["adjustable"]))
    masks=[r for r in records if set(r["styles"].values())=={"direct"}]
    def summarize(group):
        if not group:
            return None
        return dict(best=group[0]["grid"], count=len(group), worst=span(r["objective"][0] for r in group),
                    expected={p:span(r["readers"][p]["expected_score"] for r in group) for p in game.LIMITS},
                    hit={p:span(r["readers"][p]["hit"] for r in group) for p in game.LIMITS})
    return dict(pool=plan["pool"], weights=weights, grids=grids, masks=summarize(masks),
                combined=summarize(records), ranked=records)


def lock(name,data):
    path=OUT/name
    if path.exists() and fingerprint(load(path))!=fingerprint(data):
        raise ValueError(f"Refusing to change {name}")
    if not path.exists():
        save(path,data)


def main():
    corpus=normalization.articles()
    if len(corpus)!=29 or any(a.source.published_date!=DEV_DAY for a in corpus):
        raise ValueError("Development snapshot only")
    additions,archive=evidence_archive.screen(corpus)
    slices={"first":corpus[:11],"second":corpus[11:],"all":corpus}
    plans, catalogs = {},{}
    for i,(name,group) in enumerate(slices.items()):
        plans[name], catalogs[name]=create(group,additions,SEED+int(i==1))
        print(name,plans[name]["candidates"],"candidates",len(plans[name]["layouts"]),"layouts",flush=True)
    archive["covered"]=Counter(r["origin"] for r in archive["variants"] if r.get("ref") in catalogs["all"])
    lock("catalogs.json",catalogs)
    lock("archive.json",archive)
    lock("pools.json",plans)
    synthetic=load(ROOT/"results/jan2/runner/final.json")
    if synthetic["scope"]!="synthetic" or synthetic["frozen"]!=learning.prior():
        raise ValueError("Expected unchanged prior and synthetic demonstration")
    for arm,weights in (("frozen",learning.prior()),("synthetic",synthetic["adaptive"])):
        results={name:score(plans[name],group,weights) for name,group in slices.items()}
        lock(arm+".json",results)
        print(arm,{k:r["combined"] and r["combined"]["best"] for k,r in results.items()})


if __name__=="__main__":
    main()
