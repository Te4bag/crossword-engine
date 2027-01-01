"""Batch 3: one-off comparisons at recorded Batch 2 states, never new plays."""
import argparse
import json
import random
import time
from collections import Counter

from . import baseline, development, inference
from .contracts import PlayerView, Puzzle, Reading, reading_pack
from .game import player_messages
from .news import DEV_DAY, replay
from .storage import ROOT, RUNS, fingerprint, save

RUN = RUNS / "b3"
DAILY_NEURONS = 10_000
FORMAT_PROBE = 0.6181818246841431  # Batch 2 synthetic PASS, separate from the 24 plays


def load(path):
    return json.loads(path.read_bytes())


def variants(view, news_date, articles):
    """The topic tag always stays. A/B and C/D differ only by the persona field."""
    original = player_messages(view, news_date)
    full = tuple(Reading(headline=a.source.title, body=a.body) for a in articles)
    if [r.headline for r in view.news] != [r.headline for r in full]:
        raise ValueError("Reading order changed")
    expanded = player_messages(view.model_copy(update={"news": full}), news_date)

    def unlabelled(prompt):
        data = json.loads(prompt[1]["content"])
        del data["persona"]
        return [prompt[0], {"role": "user", "content": json.dumps(data, ensure_ascii=False)}]

    arms = {"A": original, "B": unlabelled(original), "C": expanded, "D": unlabelled(expanded)}
    if view.pattern.strip("_"):
        masked = view.model_copy(update={"pattern": "_" * len(view.pattern)})
        arms["masked"] = player_messages(masked, news_date)
    return arms


def design():
    """Read each saved state directly. Authenticate the inputs against original signatures."""
    b2 = baseline.RUN
    for name in ("dev-1.json", "assignment.json"):
        if load(b2 / name) != load(ROOT / "results/b2" / name):
            raise ValueError(f"Published and local {name} differ")
    puzzle = Puzzle.model_validate(load(b2 / "dev-1.json"))
    lock = load(b2 / "locked.json")
    articles = replay()
    if (puzzle.news_date != DEV_DAY or lock["corpus"] != fingerprint(
            [a.model_dump(mode="json") for a in articles])
            or lock["words"] != [w.model_dump(mode="json") for w in puzzle.words]
            or lock["grid"] != list(puzzle.grid) or lock["options"] != baseline.OPTIONS
            or lock["model"] != development.PLAYER):
        raise ValueError("Mismatch with locked development run")
    articles.sort(key=lambda a: fingerprint(str(a.source.url)))
    words = {w.id: w for w in puzzle.words}
    labels = load(b2 / "assignment.json")["entries"]
    audit = load(ROOT / "results/b2/candidates.json")["reviews"]
    kinds = {p["selected"]: p["review"] for r in audit for p in r["pairs"] if p["selected"]}
    states, requests, originals = [], {}, {}
    for play in puzzle.plays:
        folder = b2 / play.persona
        trace = load(folder / "trace.json")
        pack = reading_pack(articles, play.persona, "permitted")
        for n, (attempt, step) in enumerate(zip(play.attempts, trace, strict=True), 1):
            word = words[attempt.word]
            view = PlayerView(persona=play.persona, topic=word.topic, clue=word.clue,
                              pattern=step["pattern"], news=pack)
            arms = variants(view, puzzle.news_date, articles)
            keys = {k: baseline.request_signature(v) for k, v in arms.items()}
            record = baseline.recorded_request(arms["A"], folder / f"{n}.json", live=False)
            if (step["word"] != word.id or record["guess"] != attempt.guess
                    or step["in_topic"] != (play.persona == word.topic + "_fan")
                    or labels[word.id]["answer"] != word.answer
                    or step["guess"] != attempt.guess or step["correct"] != (attempt.guess == word.answer)
                    or labels[word.id]["clue"] != word.clue):
                raise ValueError("Stored guess or metadata differs from play")
            originals[keys["A"]] = record
            requests.update({keys[k]: v for k, v in arms.items() if k != "A"})
            revealed = len(view.pattern) - view.pattern.count("_")
            states.append(dict(persona=play.persona, turn=n, word=word.id, answer=word.answer,
                               clue=word.clue, topic=word.topic, in_topic=step["in_topic"],
                               headline_visible=labels[word.id]["headline_visible"],
                               style=labels[word.id]["style"], kind=kinds[word.id],
                               pattern=view.pattern, revealed=revealed,
                               fraction=revealed / len(view.pattern), requests=keys))
    if len(states) != 24 or len(originals) != 24 or requests.keys() & originals.keys():
        raise ValueError("Expected the 24 distinct development observations")
    return states, requests, originals


def estimate(prompt):
    # Stress case above observed restricted inputs (2,418 tokens) and above the
    # sum of maxima across the three restricted packs for full news (5,088).
    news = json.loads(prompt[1]["content"])["news"]
    inputs = 6000 if all("body" in r for r in news) else 3000
    return development.estimated_neurons(dict(model=development.PLAYER, prompt_tokens=inputs,
                                               completion_tokens=inference.MAX_TOKENS))


def preflight(states, requests, originals):
    earlier = sum(load(p)["neurons"] for p in (RUNS / "b1c6/player").glob("*.json"))
    prior = earlier + FORMAT_PROBE + sum(r["neurons"] for r in originals.values())
    stress = sum(estimate(p) for p in requests.values())
    counts = {arm: len({s["requests"][arm] for s in states if arm in s["requests"]})
              for arm in ("A", "masked", "B", "C", "D")}
    return dict(unique_by_arm=counts, calls=len(requests), prior_neurons=prior,
                stress_neurons=stress, daily_neurons=DAILY_NEURONS,
                projected_total=prior+stress)


def collect(states, requests, originals, *, live=False):
    report = preflight(states, requests, originals)
    if report["projected_total"] > DAILY_NEURONS:
        raise ValueError("Insufficient projected capacity")
    order = sorted(requests)
    random.Random(baseline.SEED).shuffle(order)
    observations = originals.copy()
    used = report["prior_neurons"]
    last_start = None
    for i, key in enumerate(order, 1):
        path = RUN / "calls" / f"{key}.json"
        prompt = requests[key]
        if live and not path.exists():
            if used + estimate(prompt) > DAILY_NEURONS:
                raise ValueError("Insufficient estimated remaining neurons")
            if last_start is not None:
                time.sleep(max(0, .25 - (time.monotonic() - last_start)))
            last_start = time.monotonic()
        try:
            record = baseline.recorded_request(prompt, path, live)
        except RuntimeError:
            record = load(path)
            if record["error"] not in {"malformed", "incomplete"}:
                raise
            # An invalid reply is missing for that pair. No dependent future turn exists.
        used += record["neurons"] if record.get("neurons") is not None else estimate(prompt)
        observations[key] = record
        if i % 10 == 0 or i == len(order):
            print(f"{i}/{len(order)} distinct requests accounted for, project use {used:.2f}", flush=True)
    return observations


def check_manifest(states, report, *, live=False):
    manifest = dict(seed=baseline.SEED, model=development.PLAYER, options=baseline.OPTIONS,
                    temperature=inference.TEMPERATURE, max_tokens=inference.MAX_TOKENS,
                    states=states, capacity=report)
    path = RUN / "manifest.json"
    if path.exists() and load(path) != manifest:
        raise ValueError("Experiment inputs changed. Refusing to overwrite the manifest.")
    if not path.exists():
        if not live:
            raise FileNotFoundError("Missing Batch 3 manifest")
        save(path, manifest)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--preflight", action="store_true")
    mode.add_argument("--live", action="store_true")
    args = parser.parse_args()
    states, requests, originals = design()
    report = preflight(states, requests, originals)
    print(json.dumps(report, indent=2), flush=True)
    if args.preflight:
        return
    check_manifest(states, report, live=args.live)
    records = collect(states, requests, originals, live=args.live)
    print("New request outcomes", Counter(records[k]["error"] or "parsed" for k in requests))


if __name__ == "__main__":
    main()
