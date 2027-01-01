"""Offline Batch 4 audit. No training writes or provider calls."""
import csv
import itertools
import json
import math
import random
from collections import Counter
from statistics import correlation, fmean

from . import game, learning, optimizer
from .learning_report import SEED, MODELS, development_inputs, key, read, scored_assignments
from .storage import ROOT, local

OUT = ROOT / "results/offline4"
READERS = tuple(game.LIMITS)


def write_table(name, rows):
    with local(OUT / name).open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def ranks(values):
    """Average ranks, with no seeded tie breaking in the correlation."""
    counts = Counter(values)
    pos, by_value = 1, {}
    for value in sorted(counts):
        by_value[value] = pos + (counts[value] - 1) / 2
        pos += counts[value]
    return [by_value[x] for x in values]


def alignment(predicted, actual):
    a, b = ranks(predicted), ranks(actual)
    counts = Counter(predicted)
    return dict(spearman=correlation(a, b) if len(counts) > 1 and len(set(b)) > 1 else None,
                unique=len(counts), tied_rows=sum(k for k in counts.values() if k > 1),
                largest_tie=max(counts.values()), top_ties=counts[min(counts)],
                actual_unique=len(set(b)))


def settings(model):
    # Symmetric intercept perturbations and ablations, specified without outcome lookup.
    w = learning.prior(model)
    return dict(default=w, lower=dict(w, intercept=-math.log(2)), higher=dict(w, intercept=math.log(2)),
                no_style=dict(w, direct=0.), no_crossing=dict(w, fraction=0.),
                no_access={k: (x if k in ("intercept","direct","fraction") else 0.) for k,x in w.items()},
                neutral_style_crossing=dict(w, direct=0., fraction=0.), zero=dict.fromkeys(w, 0.))


def fixed_pmf(probabilities):
    """Convolution over mandatory attempts in the saved states, independent conditional draws."""
    mass = [1.]
    for p in probabilities:
        mass = [q*(1-p) + r*p for q,r in zip(mass+[0.], [0.]+mass)]
    return mass


def describe(mass):
    return dict(expected_score=sum(i*p for i,p in enumerate(mass)),
                distance=sum(max(5-i, i-6, 0)*p for i,p in enumerate(mass)), hit=sum(mass[5:7]))


def summary(readers):
    means = [readers[p]["expected_score"] for p in READERS]
    penalties = [readers[p]["distance"] for p in READERS]
    return dict(scores=means, worst=max(penalties), mean=fmean(penalties),
                hit=fmean(r["hit"] for r in readers.values()))


def obj(r):
    return tuple(round(v, 12) for v in (r["worst"], r["mean"], -r["hit"]))


def reference_paths(words, articles, persona):
    """Force every outcome stream through the actual referee. Merge duplicate stopped prefixes."""
    by_clue = {w.clue:w for w in words}
    if len(by_clue) != 8:
        raise ValueError("The independent replay requires unique clue texts")
    paths = {}
    for bits in itertools.product((False,True), repeat=8):
        steps = []
        def guess(view):
            word = by_clue[view.clue]
            hit = bits[len(steps)]
            steps.append((word.id, 1 - view.pattern.count("_") / len(word.answer), hit))
            return word.answer if hit else ""
        play, _ = game.play(words, articles, persona, SEED, guess)
        paths[tuple(steps)] = (play.words_solved, play.gave_up)
    return paths


def check_engine(words, articles, paths, predictor, ranked):
    """Independent path sum vs cached recursion for every default assignment."""
    err = 0.
    for persona in READERS:
        access = {w.id:learning.access(w,articles,persona) for w in words}
        factors = {}
        for path in paths[persona]:
            for k, f, hit in path:
                for style in ("direct","indirect"):
                    row = dict(**access[k], fraction=f, direct=style=="direct", intercept=1.)
                    p = 1 / (1 + math.exp(-sum(row[name]*value for name,value in predictor.items())))
                    factors[k,f,hit,style] = p if hit else 1-p
        for item in ranked:
            mass = [0.]*9
            stop = attempts = 0.
            for path,(score, gave_up) in paths[persona].items():
                prob = math.prod(factors[k,f,y,item["styles"][k]] for k,f,y in path)
                mass[score] += prob
                stop += prob * gave_up
                attempts += prob * len(path)
            engine = item["readers"][persona]
            check = dict(**describe(mass), give_up=stop, attempts=attempts)
            err = max(err, abs(sum(mass)-1),
                      *(abs(value-engine[k]) for k,value in check.items()),
                      *(abs(x-y) for x,y in zip(mass,engine["scores"],strict=True)))
            if obj(summary(item["readers"])) != tuple(round(x,12) for x in item["objective"]):
                raise ValueError("Objective mismatch")
    if err > 1e-10:
        raise ValueError(f"Referee path error {err}")
    return err


def saved_features(words, articles):
    source = {w.id:w for w in words}
    states = {}
    for row in read("matched.csv"):
        k, persona = row["word"], row["persona"]
        word = source[k]
        x = learning.access(word,articles,persona)
        states[persona,k] = dict(**x, fraction=int(row["revealed"])/len(word.answer))
    if len(states) != 24:
        raise ValueError("Expected 24 distinct word and reader combinations")
    return states


def fixed(states, weights, assignment):
    return summary({p:describe(fixed_pmf(
        learning.predict(weights, dict(**states[p,k], direct=s=="direct"))
        for k,s in assignment.items())) for p in READERS})


def recorded(scores):
    return {k:summary({p:describe([float(i==int(row[p])) for i in range(9)])
                       for p in READERS}) for k,row in scores.items()}


def comparisons(pred, actual, chosen):
    keys = sorted(pred)
    stats = {}
    for field, fn in (("objective",obj), ("worst",lambda r:round(r["worst"],12)),
                      ("mean",lambda r:round(r["mean"],12)),
                      ("scores", lambda r:tuple(round(x,12) for x in r["scores"]))):
        result = alignment([fn(pred[k]) for k in keys], [fn(actual[k]) for k in keys])
        if field == "scores":
            stats["unique_score_triples"] = result["unique"]
        else:
            stats.update({field+"_"+name:value for name,value in result.items()})
    return dict(selected=chosen, observed_worst=actual[chosen]["worst"],
                predicted_worst=pred[chosen]["worst"], **stats)


def main():
    words, articles, variants = development_inputs()
    ids = sorted(variants)
    states = saved_features(words, articles)
    paths = {p:reference_paths(words,articles,p) for p in READERS}
    old = json.loads((ROOT/"results/b2/assignment.json").read_bytes())["entries"]
    original = key({k:r["style"] for k,r in old.items()})
    actual = recorded(scored_assignments(words,read("assignments.csv")))
    baseline = json.loads((ROOT/"results/b2/dev-1.json").read_bytes())
    saved_scores = {p["persona"]:p["words_solved"] for p in baseline["plays"]}
    if actual[original]["scores"] != [saved_scores[who] for who in READERS]:
        raise ValueError("Baseline differs from saved gameplay")
    with (ROOT/"results/b4b/rankings.csv").open(encoding="utf-8",newline="") as f:
        archived = list(csv.DictReader(f))
    details, sweep = [], []
    report = dict(original=original, ids=ids, readers=READERS,
                  observed_score_counts=Counter(str(r["scores"]) for r in actual.values()),
                  terminal_paths={p:len(v) for p,v in paths.items()}, models={})
    for model in MODELS:
        for label,w in settings(model).items():
            ranked = optimizer.rank(words,articles,variants,w,SEED)
            assert len(ranked) == 256
            predictions = dict(
                sequential={key(r["styles"]):summary(r["readers"]) for r in ranked},
                fixed={key(r["styles"]):fixed(states,w,r["styles"]) for r in ranked})
            tie_order = sorted(actual)
            random.Random(SEED).shuffle(tie_order)
            selected = {mode:min(tie_order,key=lambda k:obj(pred[k])) for mode,pred in predictions.items()}
            if selected["sequential"] != key(ranked[0]["styles"]):
                raise ValueError("Rank or tie-break mismatch")
            for mode,pred in predictions.items():
                sweep.append(dict(model=model, setting=label, mode=mode,
                                  **comparisons(pred, actual, selected[mode])))
            if label != "default":
                continue
            old_rows = [r for r in archived if r["model"]==model]
            for r, saved in zip(ranked, old_rows, strict=True):
                target = (float(saved["worst_distance"]),float(saved["mean_distance"]),-float(saved["mean_hit"]))
                if key(r["styles"]) != saved["styles"] or any(abs(x-y)>1e-12 for x,y in zip(target,r["objective"])):
                    raise ValueError("Archived ranking or prediction changed")
            info = dict(selected=selected, max_referee_error=check_engine(words,articles,paths,w,ranked))
            info["calibration"] = {}
            for visible in (False,True):
                sample = [r for r in read("matched.csv") if r["available"] == str(visible)]
                predicted = [learning.predict(w,dict(**states[r["persona"],r["word"]],direct=s=="direct"))
                             for r in sample for s in ("direct","indirect")]
                hits = sum(r[s+"_correct"]=="True" for r in sample for s in ("direct","indirect"))
                info["calibration"][str(visible)] = dict(n=len(predicted), correct=hits,
                                                         mean_probability=fmean(predicted))
            info["examples"] = {}
            info["risk"] = {}
            for item in ranked:
                code = key(item["styles"])
                if code in ("D"*8,"I"*8,original):
                    readers = item["readers"]
                    p = max(readers,key=lambda p:readers[p]["distance"])
                    mass = readers[p]["scores"]
                    info["risk"][code] = dict(reader=p, give_up=readers[p]["give_up"],
                        shortfall=sum(max(5-i,0)*x for i,x in enumerate(mass)),
                        excess=sum(max(i-6,0)*x for i,x in enumerate(mass)))
            for code in sorted(actual):
                values = dict(observed=actual[code], **{mode:r[code] for mode,r in predictions.items()})
                if code in ("D"*8,"I"*8,original,*selected.values()):
                    info["examples"][code] = values
                row = dict(model=model,styles=code)
                for mode,stats in values.items():
                    for persona,x in zip(READERS,stats["scores"]):
                        row[f"{mode}_{persona}"] = x
                    for metric in ("worst","mean","hit"):
                        row[f"{mode}_{metric}"] = stats[metric]
                details.append(row)
            info["single_indirect"] = {}
            for j,k in enumerate(ids):
                code = "D"*j+"I"+"D"*(7-j)
                info["single_indirect"][k] = {mode:r[code]["worst"]-r["D"*8]["worst"]
                    for mode,r in dict(**predictions,observed=actual).items()}
            report["models"][model] = info
    write_table("assignments.csv", details)
    write_table("sensitivity.csv", sweep)
    local(OUT/"ranking.json").write_text(json.dumps(report,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    print("PASS independent enumeration and saved baseline",original,len(details),"ranked rows",len(sweep),"checks")


if __name__ == "__main__":
    main()
