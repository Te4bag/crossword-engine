"""Batch 2 development run. Replays recorded calls unless --live is requested."""
import argparse
import hashlib
import json
import time
from dataclasses import asdict
from http.client import HTTPException

import check_puzzle

from . import development, inference, pilot
from .assignment import assign_clues
from .contracts import Candidate, Puzzle, Word
from .game import GUESS_FORMAT, LIMITS, parse_guess, play, player_messages
from .grid import Entry, arrange, render
from .news import AllIndia, replay, snapshot
from .recovery import recover_pool
from .storage import ROOT, RUNS, VALIDATOR_SHA256, Settings, fingerprint, local, save

RUN = RUNS / "b2"
REVIEW = ROOT / "results" / "b2" / "review.json"
SEED = pilot.SEED
OPTIONS = dict(development.ROLES["player"][2], response_format=GUESS_FORMAT)


def reviewed(article, record, decisions):
    """Tie a human review to the exact development wording. Never reuse it on new text."""
    if record["error"]:
        raise ValueError(f"Creator failure: {record['error']}")
    items = record["accepted"]
    key = fingerprint(items)[:16]
    labels = decisions.get(key) if items else {}
    if labels is None or set(labels) != {item["answer"] for item in items}:
        raise ValueError(f"Missing review for {article.source.title} ({key})")
    pool = []
    report = {"source": str(article.source.url), "review_id": key,
              "contract_rejections": record["rejected"], "pairs": []}
    for item in items:
        candidate = Candidate(article=article, **item)
        verdict = labels[candidate.answer]
        keep = verdict in ("name", "common")
        if keep:
            pool.append(Entry(candidate, verdict))
        report["pairs"].append(dict(item, accepted=keep, review=verdict))
    return pool, report


def collect(articles, live):
    decisions = json.loads(REVIEW.read_bytes())
    last = None

    def generate(article):
        nonlocal last
        try:
            return development.generate(article, False)
        except FileNotFoundError:
            if not live:
                raise
            if last is not None:
                time.sleep(max(0, 21 - (time.monotonic() - last)))
            last = time.monotonic()
            return development.generate(article, True)

    def review(article, record, stage):
        return reviewed(article, record, decisions[stage])

    def expand(day):
        path = RUN / "additional.json"
        if not path.exists() and live:
            save(path, snapshot(AllIndia().collect(day, offset=7)))
        return replay(path, day)

    def sufficient(pool):
        try:
            arrange(pool, SEED)
        except ValueError:
            return False
        return True

    return recover_pool(articles, generate, review, expand, sufficient, RUN, live=live)


def build(pool, articles):
    grid, numbered = render(arrange(pool, SEED))
    assignment = assign_clues({k: p.entry.candidate for k, p in numbered.items()},
                              articles, seed=SEED)
    words = tuple(Word(id=key, direction="down" if p.down else "across",
                       row=p.row+1, col=p.col+1, answer=p.entry.answer,
                       clue=assignment.entries[key].clue, topic=p.entry.candidate.article.topic,
                       source=p.entry.candidate.article.source) for key, p in numbered.items())
    return grid, words, assignment


def recorded_guess(view, path, live, *, news_date):
    return recorded_request(player_messages(view, news_date), path, live)


def request_signature(prompts):
    return fingerprint([development.PLAYER, prompts, OPTIONS, inference.TEMPERATURE,
                        inference.MAX_TOKENS])


def recorded_request(prompts, path, live):
    """One write-ahead marker per attempt. Even a crash cannot silently reroll a guess."""
    model = development.PLAYER
    signature = request_signature(prompts)
    if path.exists():
        record = json.loads(path.read_bytes())
        if record["signature"] != signature:
            raise ValueError("Stored attempt does not match the current view and settings")
    else:
        if not live:
            raise FileNotFoundError(f"No cached attempt for {path.name}")
        settings = Settings.load("cloudflare", requested_model=model)
        if settings.model != model:
            raise ValueError("Cloudflare model differs from the approved player")
        record = dict(signature=signature, error="pending")
        with local(path).open("x", encoding="utf-8") as out:
            json.dump(record, out)
        start = time.monotonic()
        try:
            result = inference.complete(settings, model, prompts, OPTIONS)
        except (inference.InferenceFailure, OSError, HTTPException, ValueError, AttributeError,
                TypeError, KeyError, IndexError) as exc:
            record["error"] = str(exc) if isinstance(exc, inference.InferenceFailure) else type(exc).__name__
        else:
            record.update({k: v for k, v in asdict(result).items() if k != "text"})
            record["raw_content"] = result.text
            if result.finish != "stop":
                record["error"] = "incomplete"
            else:
                try:
                    record["guess"] = parse_guess(result.text)
                except (ValueError, TypeError):
                    record["error"] = "malformed"
                else:
                    record["error"] = None
        record["seconds"] = round(time.monotonic() - start, 3)
        save(path, record)
    if record["error"]:
        raise RuntimeError(f"{record['error']} at {path.name}. Preserved without scoring or retry.")
    if parse_guess(record["raw_content"]) != record["guess"]:
        raise ValueError("Stored guess and original response disagree")
    return record


def play_all(words, articles, live, *, news_date):
    if {word.source.published_date for word in words} != {news_date}:
        raise ValueError("All puzzle entries must share the puzzle news date")
    plays = []
    for persona in LIMITS:
        responses = []

        def guess(view):
            path = RUN / persona / f"{len(responses)+1}.json"
            record = recorded_guess(view, path, live, news_date=news_date)
            responses.append(record)
            return record["guess"]

        result, trace = play(words, articles, persona, SEED, guess)
        for attempt, response in zip(trace, responses, strict=True):
            attempt["usage"] = {k: response.get(k) for k in (
                "prompt_tokens", "completion_tokens", "total_tokens", "neurons", "seconds")}
        save(RUN / persona / "trace.json", trace)
        print(persona, result.words_solved, "solved in", len(trace), "attempts, gave up:",
              result.gave_up, flush=True)
        plays.append(result)
    return tuple(plays)


def run(live=False):
    if hashlib.sha256((ROOT / "check_puzzle.py").read_bytes()).hexdigest() != VALIDATOR_SHA256:
        raise ValueError("Original checker checksum mismatch")
    pool, articles = collect(replay(), live)
    grid, words, assignment = build(pool, articles)
    lock = dict(grid=list(grid), words=[w.model_dump(mode="json") for w in words],
                seed=SEED, model=development.PLAYER, options=OPTIONS,
                corpus=fingerprint([a.model_dump(mode="json") for a in articles]))
    path = RUN / "locked.json"
    if path.exists() and json.loads(path.read_bytes()) != lock:
        raise ValueError("The development puzzle is already locked")
    save(path, lock)
    assignment.save(RUN / "assignment.json")
    print("Locked grid", *grid, sep="\n", flush=True)
    news_date = words[0].source.published_date
    plays = play_all(words, articles, live, news_date=news_date)
    puzzle = Puzzle(puzzle_id="dev-1", news_date=news_date, grid=grid, words=words, plays=plays)
    data = puzzle.model_dump(mode="json")
    errors = check_puzzle.check(data)
    if errors:
        raise ValueError(errors)
    save(RUN / "dev-1.json", data)
    return data


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true", help="Allow missing development calls")
    run(parser.parse_args().live)
