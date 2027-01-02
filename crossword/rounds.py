"""Offline creator decision and update journal. This module never requests a player call."""
import hashlib
import json
import re
from datetime import date

import check_puzzle

from . import game, learning, optimizer, pool_selection
from .news import DEV_DAY
from .storage import ROOT, VALIDATOR_SHA256, fingerprint, save


def config(seed, scope, strength):
    if scope not in ("synthetic", "training"):
        raise ValueError("Development and evaluation runs cannot create model updates")
    return dict(seed=seed, scope=scope, strength=strength, controller="availability",
                centers={m: learning.prior(m) for m in learning.MODELS},
                token_version=learning.TOKEN_VERSION, limits=game.LIMITS)


def _validate_scope(day, articles, scope):
    if day == DEV_DAY or any(a.source.published_date != day for a in articles):
        raise ValueError("Development or mixed-day data cannot enter the learning journal")
    if scope == "training" and day not in {date(2026, 12, d) for d in range(21, 26)}:
        raise ValueError("Outside the training split")
    if scope == "synthetic" and any(a.source.url.host != "example.org" for a in articles):
        raise ValueError("Synthetic runs require invented example.org articles")


def _snapshot(words, articles, variants, evidence):
    return fingerprint([[w.model_dump(mode="json",exclude={"clue"}) for w in words],
                        [a.model_dump(mode="json") for a in articles], variants, evidence])


def _load(path, conf):
    if not path.exists():
        return dict(config=conf, rounds=[], pending=None)
    state = json.loads(path.read_bytes())
    if conf != state["config"]:
        raise ValueError("Cannot change a frozen experiment configuration")
    return state


def _model(history, conf):
    return history[-1]["after"] if history else conf["centers"]


def plan(path, words, articles, variants, evidence, *, seed, scope, strength=1.0, pool=None):
    """Lock the shared choice before play. An interrupted call returns the identical plan."""
    conf = config(seed, scope, strength)
    day = words[0].source.published_date
    _validate_scope(day, articles, scope)
    if len(words) != 8 or any(w.source.published_date != day for w in words):
        raise ValueError("Expected eight same-day entries")
    state = _load(path, conf)
    signature = _snapshot(words, articles, variants, evidence)
    pool_hash = pool_selection.signature(pool, articles) if pool is not None else None
    if state["pending"]:
        if state["pending"].get("pool_hash") != pool_hash:
            raise ValueError("Pending pool changed")
        if pool is None and state["pending"]["input"] != signature:
            raise ValueError("Pending grid or clues changed")
        return state["pending"]
    history = state["rounds"]
    if len(history) >= 5 or history and history[-1]["day"] >= day.isoformat():
        raise ValueError("Expected a new chronological round")
    current = _model(history, conf)
    previous = _model(history[:-1], conf)
    weights = current["availability"], conf["centers"]["availability"], previous["availability"]
    if pool is None:
        compare = optimizer.compare(words, articles, variants, *weights, seed)
        shadow = optimizer.rank(words, articles, variants, current["d07"], seed)[0]
    else:
        compare = pool_selection.compare(pool, articles, *weights, seed)
        shadow = pool_selection.ranked(pool, articles, current["d07"], seed)[0]
        chosen = next(g for g in pool if pool_selection.identifier(g) == compare["selected"]["grid_id"])
        words, variants, evidence = chosen["words"], chosen["variants"], chosen["evidence"]
        signature = _snapshot(words, articles, variants, evidence)
    options = []
    for w in words:
        for style, clue in variants[w.id].items():
            if w.answer in re.sub("[^A-Z]", "", clue.upper()):
                raise ValueError("Clue contains answer")
            for persona in game.LIMITS:
                options.append(dict(word=w.id, persona=persona, style=style,
                                    selected=compare["selected"]["styles"][w.id] == style,
                                    **learning.features(w, articles, persona, style, clue, 0, evidence[w.id])))
    # Convert tuples before handing the plan to its caller for consistent resume semantics.
    state["pending"] = json.loads(json.dumps(dict(input=signature, day=day.isoformat(),
        round=len(history)+1, before=current, comparison=compare, shadow=shadow,
        wording=variants, options=options, **({"pool_hash":pool_hash} if pool is not None else {}))))
    save(path, state)
    return state["pending"]


def complete(path, puzzle, articles, variants, evidence, *, seed, scope, strength=1.0):
    """Commit one validated result atomically. Repeated delivery is a no-op."""
    conf = config(seed, scope, strength)
    state = _load(path, conf)
    history = state["rounds"]
    _validate_scope(puzzle.news_date, articles, scope)
    data = puzzle.model_dump(mode="json")
    signature = fingerprint(data)
    if history and history[-1]["puzzle_hash"] == signature:
        return history[-1]
    pending = state["pending"]
    if not pending or pending["day"] != puzzle.news_date.isoformat():
        raise ValueError("No matching locked decision")
    if hashlib.sha256((ROOT / "check_puzzle.py").read_bytes()).hexdigest() != VALIDATOR_SHA256:
        raise ValueError("Unexpected validator version")
    errors = check_puzzle.check(data)
    if errors:
        raise ValueError(errors)
    if {p.persona for p in puzzle.plays} != set(game.LIMITS):
        raise ValueError("Expected one complete play per reader")
    styles = pending["comparison"]["selected"]["styles"]
    if any(w.clue != variants[w.id][styles[w.id]] for w in puzzle.words):
        raise ValueError("Played clues differ from the locked choice")
    if _snapshot(puzzle.words, articles, variants, evidence) != pending["input"]:
        raise ValueError("Changed grid, sources or clue options")
    words = {w.id:w for w in puzzle.words}
    attempted, scores = [], {}
    for play in puzzle.plays:
        answers = iter(play.attempts)
        def response(view):
            item = next(answers, None)
            if item is None or not re.fullmatch("[A-Z]*", item.guess) or item.guess == "PASS":
                raise ValueError("Missing or malformed attempt")
            return item.guess
        expected, trace = game.play(puzzle.words, articles, play.persona, seed, response)
        if expected != play:
            raise ValueError("Play diverges from referee order, score or stopping")
        scores[play.persona] = dict(score=play.words_solved, gave_up=play.gave_up,
                                    attempts=len(trace), distance=optimizer.distance(play.words_solved))
        for step in trace:
            word = words[step["word"]]
            fraction = 1 - step["pattern"].count("_") / len(word.answer)
            x = learning.features(word, articles, play.persona, styles[word.id], word.clue,
                                  fraction, evidence[word.id])
            attempted.append(dict(word=word.id, persona=play.persona, pattern=step["pattern"],
                                  correct=step["correct"], **x))
    cumulative = [x for entry in history for x in entry["attempted"]] + attempted
    after = {m: learning.fit(cumulative, conf["centers"][m], strength) for m in learning.MODELS}
    losses = {m: learning.losses(pending["before"][m], attempted) for m in learning.MODELS}
    entry = dict(**pending, puzzle_hash=signature, scores=scores, attempted=attempted,
                 cumulative_attempts=len(cumulative), pre_update_losses=losses, after=after)
    history.append(entry)
    state["pending"] = None
    save(path, state)
    return entry
