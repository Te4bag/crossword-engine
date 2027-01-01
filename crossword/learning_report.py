"""Offline 4b diagnostics. Development outcomes are for scoring only. No official state writes."""
import csv
import json
import math
import random
from collections import defaultdict
from datetime import date, datetime, timezone
from statistics import correlation, mean, pstdev

from . import grid, learning, optimizer
from .contracts import Article, Candidate, Source, Word
from .game import LIMITS
from .news import replay
from .storage import ROOT, local

OUT = ROOT / "results/b4b"
SEED = 16122026
MODELS = ("availability", "d07")
STYLES = ("direct", "indirect")


def read(name):
    with (ROOT / "results/b3b" / name).open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def table(name, rows):
    with local(OUT / name).open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def key(assignment):
    """Signed choices in ascending grid ID order, D for direct and I for indirect."""
    return "".join(assignment[k][0].upper() for k in sorted(assignment))


def distance(score):
    return max(5 - score, score - 6, 0)


def benchmark(rows):
    """Exact uniform population. Seed variation is the dispersion of one random draw."""
    samples = {p: [int(r[p]) for r in rows] for p in LIMITS}
    distribution = {}
    for p, scores in samples.items():
        distribution[p] = dict(min=min(scores), max=max(scores), mean=mean(scores), sd=pstdev(scores),
                               hits=sum(distance(s) == 0 for s in scores),
                               mean_distance=mean(map(distance, scores)))
    joint_hits = [all(distance(int(r[p])) == 0 for p in LIMITS) for r in rows]
    means = [mean(distance(int(r[p])) for p in LIMITS) for r in rows]
    worst = [max(distance(int(r[p])) for p in LIMITS) for r in rows]
    return dict(n=len(rows), readers=distribution, joint_hits=sum(joint_hits),
                joint_rate=mean(joint_hits), mean_distance=mean(means), worst_reader_mean=max(
                    d["mean_distance"] for d in distribution.values()),
                expected_worst=mean(worst), sd_mean_distance=pstdev(means))


def development_inputs():
    """Read the pre-play assignment and articles independently of the score lookups."""
    folder = ROOT / "results/b2"
    words = tuple(Word.model_validate(w) for w in json.loads((folder / "dev-1.json").read_bytes())["words"])
    groups = json.loads((folder / "candidates.json").read_bytes())["reviews"]
    variants = {p["selected"]: {s: p[s] for s in STYLES}
                for g in groups for p in g["pairs"] if p["selected"] and p["accepted"]}
    if len(variants) != 8 or any(w.clue not in variants[w.id].values() for w in words):
        raise ValueError("Missing or changed development clue")
    return words, tuple(replay()), variants


def scored_assignments(words, rows):
    """Check the published table rather than treating its 256 indices as independent plays."""
    lookup = {}
    for r in rows:
        styles = {w.id: r[w.id] for w in words}
        if set(styles.values()) - set(STYLES) or key(styles) in lookup:
            raise ValueError("Invalid assignment table")
        scores = [int(r[p]) for p in LIMITS]
        if sum(distance(s) == 0 for s in scores) != int(r["in_target"]):
            raise ValueError("Incorrect target count")
        lookup[key(styles)] = r
    if len(lookup) != 256:
        raise ValueError("Expected 256 distinct assignments")
    return lookup


def contrast_ranking(ranking, lookup, subset):
    """Filter an already frozen ordering. Look up actual fixed-state results only afterwards."""
    choices = [item for item in ranking if key(item["styles"]) in subset]
    first = choices[0]
    chosen = key(first["styles"])
    realized = lookup[chosen]
    def cost(r):
        misses = [distance(int(r[p])) for p in LIMITS]
        return max(misses), mean(misses), -int(r["in_target"]) / len(LIMITS)
    best = min(cost(lookup[k]) for k in subset)
    actual = cost(realized)
    tied = [r for r in choices if all(math.isclose(a, b, rel_tol=0, abs_tol=1e-12)
            for a, b in zip(first["objective"], r["objective"], strict=True))]
    return dict(selected=chosen, tied=len(tied), scores=[int(realized[p]) for p in LIMITS],
                predicted_objective=first["objective"], observed_worst=actual[0],
                observed_mean=actual[1], worst_regret=actual[0]-best[0], mean_regret=actual[1]-best[1],
                joint_hit=actual[0] == 0, ties_with_joint_hit=sum(
                    int(lookup[key(r["styles"])]["in_target"]) == 3 for r in tied))


def paired_features(words, articles, variants, matches):
    """Both variants use the exact same reference article, regardless of assigned style."""
    by_id = {w.id: w for w in words}
    source = {a.source.url: a.body for a in articles}
    rows = []
    for r in matches:
        w = by_id[r["word"]]
        for style in STYLES:
            clue = variants[w.id][style]
            if (clue != r[style + "_clue"] or w.answer != r["answer"]
                    or r[style + "_correct"] not in ("True", "False")):
                raise ValueError("Clue or score differs from matched development record")
            x = learning.features(w, articles, r["persona"], style, clue,
                                  int(r["revealed"]) / len(w.answer), source[w.source.url])
            for feature in ("available", "in_topic", "headline_visible"):
                if bool(x[feature]) != (r[feature] == "True"):
                    raise ValueError(f"Changed reading feature {feature}")
            rows.append(dict(word=w.id, answer=w.answer, persona=r["persona"], pattern=r["pattern"],
                             style=style, correct=r[style + "_correct"] == "True", **x,
                             **{model: learning.predict(learning.prior(model), x) for model in MODELS}))
    return rows


def feature_groups(rows, weights):
    """A collision means the same feature vector receives incompatible observed labels."""
    groups = defaultdict(list)
    for row in rows:
        groups[tuple(row[k] for k in weights if k != "intercept")].append(row)
    conflicts = [g for g in groups.values() if len({r["correct"] for r in g}) > 1]
    return dict(vectors=len(groups), repeated_groups=sum(len(g) > 1 for g in groups.values()),
                conflicting_groups=len(conflicts), conflicting_rows=sum(map(len, conflicts)),
                minimum_classification_errors=sum(min(sum(r["correct"] for r in g),
                   sum(not r["correct"] for r in g)) for g in groups.values()))


def pairs(rows):
    by_state = defaultdict(dict)
    for r in rows:
        by_state[r["word"], r["persona"]][r["style"]] = r
    for data in by_state.values():
        yield data["direct"], data["indirect"]


def signals(rows, field):
    """Test whether greater overlap or probability orders a discordant pair correctly."""
    values = []
    for d, i in pairs(rows):
        if d[field] is None or i[field] is None:
            continue
        values.append((d[field], i[field], int(d["correct"])-int(i["correct"])))
    diffs = [(a-b, change) for a, b, change in values]
    both = [x for d, i, _ in values for x in (d, i)]
    return dict(pairs=len(values), mean_difference=mean(x for x, _ in diffs) if values else None,
                style_correlation=correlation(both, [1, 0]*len(values)) if len(set(both)) > 1 else None,
                changed_correctness=sum(y != 0 for _, y in diffs),
                direction_matched=sum(x*y > 0 for x, y in diffs),
                direction_wrong=sum(x*y < 0 for x, y in diffs),
                unresolved=sum(y != 0 and x == 0 for x, y in diffs),
                unequal_on_unchanged=sum(y == 0 and x != 0 for x, y in diffs))


def development():
    words, articles, variants = development_inputs()
    # Predict all rankings without access to matched guesses or the lookup table.
    rankings = {m: optimizer.rank(words, articles, variants, learning.prior(m), SEED) for m in MODELS}
    scores = scored_assignments(words, read("assignments.csv"))
    matches = read("matched.csv")
    rows = paired_features(words, articles, variants, matches)
    table("features.csv", rows)
    ids = {w.answer: w.id for w in words}
    subsets = {"all": set(scores), "four_four": {k for k, r in scores.items() if r["direct_count"] == "4"},
               "balanced": {k for k, r in scores.items() if r["balanced"] == "True"}}
    for name in ("RANGBAAZ", "ISRAR"):
        for style in STYLES:
            subsets[f"{name}_{style}"] = {k for k, r in scores.items() if r[ids[name]] == style}
    result = {}
    for group, keys in subsets.items():
        random_baseline = benchmark([scores[k] for k in sorted(keys)])
        result[group] = dict(uniform=random_baseline, **{
            m: contrast_ranking(ranking, scores, keys) for m, ranking in rankings.items()})
    rank_rows = []
    for model, ranking in rankings.items():
        for rank, item in enumerate(ranking, 1):
            code = key(item["styles"])
            row = scores[code]
            worst, avg, negative_hit = item["objective"]
            rank_rows.append(dict(model=model, rank=rank, styles=code, worst_distance=worst,
                                  mean_distance=avg, mean_hit=-negative_hit, observed_joint=int(row["in_target"]) == 3,
                                  observed_mean_distance=mean(distance(int(row[p])) for p in LIMITS)))
    table("rankings.csv", rank_rows)
    contrasts = {}
    for name in (None, "RANGBAAZ", "ISRAR"):
        use = [r for r in rows if r["answer"] != name]
        contrasts[name or "none"] = {k: signals(use, k) for k in
                                     (*MODELS, "visible_overlap", "creator_only_overlap")}
    calibration = {model: dict(**learning.losses(learning.prior(model), rows),
                                **feature_groups(rows, learning.prior(model))) for model in MODELS}
    return dict(grid_ids=sorted(variants), benchmark=result, calibration=calibration,
                contrast_omitting=contrasts)

def fixture(number):
    """Invented puzzles only, unrelated to the development and official news."""
    day = date(2001, 1, number)
    entries = []
    for i, answer in enumerate(("TRAILER", "WICKET", "ALBUM", "BUDGET", "MEDAL", "MERGER",
                                "ACTOR", "SINGER")):
        title = f"Bulletin {i}" if (i + number) % 3 == 0 else f"{answer} bulletin"
        source = Source(title=title, published_date=day, url=f"https://example.org/{number}/{i}")
        article = Article(source=source, published_at=datetime(2001,1,number,tzinfo=timezone.utc),
                          topic=grid.TOPICS[(i+number) % 3], body=f"Event {i} concerned {answer} this week.")
        c = Candidate(article=article, answer=answer, evidence=article.body,
                      direct=f"Event {i} this week", indirect=f"Another question {i}")
        entries.append(grid.Entry(c, "name" if i == 0 else "common"))
    layout = grid.arrange(entries, 42)
    board, numbering = grid.render(layout)
    words, variants, evidence = [], {}, {}
    for k,p in numbering.items():
        c = p.entry.candidate
        variants[k] = dict(direct=c.direct, indirect=c.indirect)
        evidence[k] = c.evidence
        words.append(Word(id=k, direction="down" if p.down else "across", row=p.row+1, col=p.col+1,
                          answer=c.answer, topic=c.article.topic, source=c.article.source, clue=c.direct))
    return board, tuple(words), tuple(e.candidate.article for e in entries), variants, evidence


def simulate(path, number):
    from . import rounds, game
    from .contracts import Puzzle
    board, words, articles, variants, evidence = fixture(number)
    conf = dict(seed=SEED, scope="synthetic")
    choice = rounds.plan(path, words, articles, variants, evidence, **conf)
    styles = choice["comparison"]["selected"]["styles"]
    words = tuple(w.model_copy(update={"clue":variants[w.id][styles[w.id]]}) for w in words)
    rng = random.Random(SEED + number)
    def guess(view):
        word = next(w for w in words if w.clue == view.clue)
        visible = learning.access(word, articles, view.persona)["available"]
        fraction = 1 - view.pattern.count("_") / len(view.pattern)
        # Fixed invented response process with high success when evidence is present.
        p = min(.98, .32 + .56 * visible + .05 * (styles[word.id]=="direct") + .10 * fraction)
        return word.answer if rng.random() < p else ""
    plays = [game.play(words, articles, p, SEED, guess)[0] for p in LIMITS]
    puzzle = Puzzle(puzzle_id=f"synthetic-{number}", news_date=words[0].source.published_date,
                    grid=board, words=words, plays=plays)
    return rounds.complete(path, puzzle, articles, variants, evidence, **conf)


def sensitivity(log):
    """Same attempted labels and features for every prior. No counterfactual labels imputed."""
    results = []
    for model in MODELS:
        center = learning.prior(model)
        settings = {
            "default": (center, 1.0), "weak": (center, .25), "strong": (center, 4.0),
            "low_intercept": (dict(center,intercept=-math.log(2)), 1.0),
            "high_intercept": (dict(center,intercept=math.log(2)), 1.0),
            "neutral_clue_crossing": (dict(center,direct=0.,fraction=0.),1.0),
            "zero": ({k:0. for k in center},1.0)}
        for case, (start, strength) in settings.items():
            history, weights = [], start
            for n, entry in enumerate(log,1):
                sample = entry["attempted"]
                losses = learning.losses(weights,sample)
                history.extend(sample)
                after = learning.fit(history,start,strength)
                # Probe the impact of this update on a common, unplayed synthetic next grid.
                _, words, articles, variants, _ = fixture(n+1)
                probe = optimizer.compare(words, articles, variants, after, start, weights, SEED)
                base = optimizer.rank(words,articles,variants,entry["after"][model],SEED)[0]
                styles = probe["selected"]["styles"]
                shift = max(abs(learning.predict(after,r)-learning.predict(entry["after"][model],r))
                            for r in history)
                results.append(dict(model=model,case=case,round=n,lambda_value=strength,
                    attempts=len(sample), cumulative=len(history), **losses, **after,
                    max_prediction_gap_from_default=shift, next_styles=key(styles),
                    next_diff_from_default=sum(styles[k]!=v for k,v in base["styles"].items()),
                    next_diff_from_frozen=len(probe["frozen"]["changed"]),
                    next_diff_from_previous=len(probe["previous"]["changed"]),
                    next_predicted_worst_gain=probe["previous"]["predicted_gain"]["worst_distance"]))
                weights = after
    return results


def main():
    from tempfile import TemporaryDirectory
    from pathlib import Path
    from .storage import CACHE
    report = development()
    CACHE.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=CACHE) as tmp:
        journal = Path(tmp) / "experiment.json"
        log = [simulate(journal,n) for n in range(1,6)]
        local(OUT/"synthetic_log.json").write_bytes(journal.read_bytes())
    rows = sensitivity(log)
    for model in MODELS:
        table(model+"_sensitivity.csv",[r for r in rows if r["model"]==model])
    local(OUT/"development.json").write_text(json.dumps(report,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    print("Synthetic rounds",len(log),"cumulative observations",log[-1]["cumulative_attempts"])
    print("Sensitivity comparisons",len(rows))


if __name__ == "__main__":
    main()
