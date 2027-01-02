"""Five chronological rounds. The default command is synthetic and never connects to a provider."""
import argparse
import hashlib
import json
import re
from collections import Counter
from datetime import date

import check_puzzle

from . import baseline, development, game, inference, optimizer, rounds, safeguards
from .contracts import Article, Puzzle, Word
from .news import TRAINING_DAYS
from .storage import ROOT, RUNS, VALIDATOR_SHA256, fingerprint, local, save

SEED = baseline.SEED
SYNTHETIC = tuple(date(2001, 1, d) for d in range(1, 6))
DAILY_NEURONS = 10000
MAX_TURNS = 5 * len(game.LIMITS) * 8


def read(path):
    return json.loads(path.read_bytes())


def lock(path, data):
    """Immutable input or output. Normalize tuples before comparing a replay."""
    if path.exists():
        if fingerprint(read(path)) != fingerprint(data):
            raise ValueError(f"Changed checkpoint {path.name}")
    else:
        save(path, data)


def configuration(scope, days):
    if hashlib.sha256((ROOT / "check_puzzle.py").read_bytes()).hexdigest() != VALIDATOR_SHA256:
        raise ValueError("Original checker checksum mismatch")
    config = dict(learning=rounds.config(SEED, scope, 1.0), dates=[d.isoformat() for d in days],
                  validator=VALIDATOR_SHA256, temperature=inference.TEMPERATURE,
                  max_tokens=inference.MAX_TOKENS, options=baseline.OPTIONS,
                  player=development.PLAYER if scope == "training" else "synthetic",
                  persona_label=False, max_turns=MAX_TURNS, neurons=DAILY_NEURONS)
    if scope == "training":
        # Protect collected dates from changes to prompts, scoring or selection on resume.
        config["modules"] = {p.name:hashlib.sha256(p.read_bytes()).hexdigest()
                             for p in (ROOT/"crossword").glob("*.py")}
    return config


def synthetic_build(day):
    from .learning_report import fixture
    board, words, articles, variants, evidence = fixture(day.day)
    return dict(grid=board, words=words, articles=articles, variants=variants,
                evidence=evidence, diagnostics=dict(synthetic=True, requests=0, tokens=0))


def synthetic_response(prompts):
    """Deterministic fixture solver with access only to the unlabelled request."""
    data = json.loads(prompts[1]["content"])
    event = re.search(r"\d+", data["clue"])
    for item in data["news"]:
        match = re.search(r"Event (\d+) concerned ([A-Z]+)", item.get("body",""))
        if match and event and match[1] == event[0]:
            return json.dumps({"guess":match[2]})
    # Use a uniquely matching visible headline if available.
    pattern = data["pattern"].replace("_", ".")
    hints = {w for item in data["news"] for w in item["headline"].split()
             if w.isupper() and re.fullmatch(pattern, w)}
    return json.dumps({"guess":hints.pop() if len(hints) == 1 else "PASS"})


def prepare(day, directory, folder, scope, live):
    """Snapshot the exact grid, evidence, offered wording and reader corpus before planning."""
    path = folder / "build.json"
    if path.exists():
        snapshot = read(path)
        data = snapshot["data"]
        if fingerprint(data) != snapshot["hash"]:
            raise ValueError("Changed build snapshot")
    else:
        if scope == "training":
            from . import training_build
            result = training_build.build(day, directory, seed=SEED, live=live)
        else:
            result = synthetic_build(day)
        data = dict(result, words=[w.model_dump(mode="json") for w in result["words"]],
                    articles=[a.model_dump(mode="json") for a in result["articles"]])
    words = tuple(Word.model_validate(w) for w in data["words"])
    articles = tuple(Article.model_validate(a) for a in data["articles"])
    rounds._validate_scope(day, articles, scope)
    variants, evidence = data["variants"], data["evidence"]
    if len({w.source.url for w in words}) != 8 or len(words) != 8:
        raise ValueError("Expected eight distinct sources")
    if any(w.source.published_date != day for w in words):
        raise ValueError("Wrong puzzle day")
    if any(sum(w.topic == topic for w in words) < 2 for topic in ("sports","entertainment","current_affairs")):
        raise ValueError("Missing required topic coverage")
    for w in words:
        passages = evidence[w.id]
        if isinstance(passages, str):
            passages = [passages]
        if not any(safeguards.contains(p, w.answer) for p in passages):
            raise ValueError("Missing answer in source evidence")
        if not variants[w.id] or len(set(variants[w.id].values())) != len(variants[w.id]):
            raise ValueError("Missing or repeated clue wording")
        if any(safeguards.contains(c, other.answer) for c in variants[w.id].values() for other in words):
            raise ValueError("Clue exposes a grid answer")
    errors = check_puzzle.check(dict(puzzle_id="preflight", news_date=day.isoformat(),
        grid=data["grid"], words=data["words"], plays=[
            dict(persona=p, attempts=[], gave_up=False, words_solved=0) for p in game.LIMITS]))
    if errors:
        raise ValueError(errors)
    lock(path, dict(hash=fingerprint(data), data=data))
    return data, words, articles


def reserve(prompts):
    # Stress allowance for the actual rendered pack and the full possible completion.
    size = len(json.dumps(prompts, ensure_ascii=False).encode())
    return development.estimated_neurons(dict(model=development.PLAYER,
        prompt_tokens=max(3000, 300+(size+1)//2), completion_tokens=inference.MAX_TOKENS))


def authorize(count, used, allowance):
    if count >= MAX_TURNS:
        raise RuntimeError("Player call cap reached")
    # Keep the remaining approved workload and 20% contingency at the 3k-input stress rate.
    remaining = MAX_TURNS - count - 1 + MAX_TURNS//5
    if used + allowance + remaining*reserve([]) > DAILY_NEURONS:
        raise RuntimeError("Insufficient projected player capacity")


def turn(prompts, path, scope, live):
    if scope == "synthetic" and not path.exists():
        signature = baseline.request_signature(prompts)
        with local(path).open("x", encoding="utf-8") as stream:
            json.dump(dict(signature=signature, error="pending"), stream)
        raw = synthetic_response(prompts)
        record = dict(signature=signature, raw_content=raw, neurons=0, finish="stop")
        try:
            record.update(guess=game.parse_guess(raw), error=None)
        except (ValueError, TypeError):
            record.update(error="malformed")
        save(path, record)
    # The existing transport checkpoints first responses and refuses pending or failed attempts.
    return baseline.recorded_request(prompts, path, live=live and scope == "training")


def play_day(folder, day, words, articles, scope, live, used):
    plays, usage = [], []
    for persona in game.LIMITS:
        responses = []

        def guess(view):
            prompts = game.unlabelled_player_messages(view, day)
            path = folder / persona / f"{len(responses)+1}.json"
            estimate = reserve(prompts)
            if not path.exists():
                authorize(used["turns"], used["neurons"], estimate)
            record = turn(prompts, path, scope, live)
            reported = record.get("neurons")
            charge = reported if reported is not None else estimate
            used["turns"] += 1
            used["neurons"] += charge
            responses.append(dict(signature=record["signature"], charged=charge, reported=reported,
                input_tokens=record.get("prompt_tokens"), output_tokens=record.get("completion_tokens"),
                reasoning_tokens=record.get("reasoning_tokens"), seconds=record.get("seconds")))
            return record["guess"]

        play, trace = game.play(words, articles, persona, SEED, guess)
        for step, row in zip(trace, responses, strict=True):
            step["usage"] = row
        lock(folder / persona / "trace.json", trace)
        usage.extend(responses)
        plays.append(play)
    return tuple(plays), dict(turns=len(usage), neurons=sum(r["charged"] for r in usage),
                              estimated=sum(r["reported"] is None for r in usage))


def difficulty(words, articles, variants, plan):
    ranked = optimizer.rank(words, articles, variants, plan["before"]["availability"], SEED)
    if ranked[0]["styles"] != plan["comparison"]["selected"]["styles"]:
        raise ValueError("Locked controller choice differs from the pre-play model")
    ranges = {}
    for persona in game.LIMITS:
        ranges[persona] = {}
        for metric in ("expected_score", "distance", "hit"):
            values = [r["readers"][persona][metric] for r in ranked]
            ranges[persona][metric] = [min(values), max(values)]
    return ranges


def summary(entry, audit):
    comparison = entry["comparison"]
    styles = comparison["selected"]["styles"]
    rows = entry["attempted"]
    changes = {}
    for ref in ("frozen","previous"):
        prior = comparison[ref]
        changes[ref] = dict(changed=prior["changed"], reason=prior["reason"],
            reference_styles=prior["under_own_model"]["styles"],
            reference_objective_under_current=prior["under_current_model"]["objective"],
            predicted_gain=prior["predicted_gain"])
    return dict(round=entry["round"], day=entry["day"], scores=entry["scores"],
        cumulative_attempts=entry["cumulative_attempts"], attempts=len(rows),
        available=sum(r["available"] for r in rows), exposed=sum(r["fraction"] > 0 for r in rows),
        direct_attempts=sum(r["direct"] for r in rows), style_mix=Counter(styles.values()),
        adjustable=comparison["adjustable"], assignments=comparison["assignments"], styles=styles,
        selected_objective=comparison["selected"]["objective"], predictions=changes,
        before=entry["before"], after=entry["after"], losses=entry["pre_update_losses"],
        puzzle_hash=entry["puzzle_hash"], **audit)


def run(directory, *, scope="synthetic", live=False):
    """Resume a single experiment. Only training can access real inputs or call providers."""
    days = TRAINING_DAYS if scope == "training" else SYNTHETIC
    if live and scope != "training":
        raise ValueError("Synthetic runs cannot request inference")
    if scope == "training" and not live and not (directory / "config.json").exists():
        raise FileNotFoundError("No saved training run to replay")
    config = configuration(scope, days)
    lock(directory / "config.json", config)
    journal = directory / "journal.json"
    cfg = dict(scope=scope, seed=SEED)
    state = rounds._load(journal, config["learning"])
    history = state["rounds"]
    if [e["day"] for e in history] != config["dates"][:len(history)]:
        raise ValueError("Expected chronological round history")
    if state["pending"] and (len(history) == len(days)
                            or state["pending"]["day"] != config["dates"][len(history)]):
        raise ValueError("Unexpected pending date")
    if (directory / "final.json").exists() and (
            len(history) != len(days) or read(directory / "final.json")["journal"] != fingerprint(state)):
        raise ValueError("Final summary differs from the saved journal")
    used = dict(turns=0, neurons=0.)
    log = []
    for index, day in enumerate(days):
        folder = directory / "dates" / day.isoformat()
        if index < len(history):
            entry = history[index]
            plan = read(folder / "plan.json")
            if any(entry[k] != v for k,v in plan.items()):
                raise ValueError("Journal differs from the locked plan")
            if fingerprint(read(folder/"puzzle.json")) != entry["puzzle_hash"]:
                raise ValueError("Changed completed puzzle")
            audit = read(folder / "audit.json")
            if audit["player"]["turns"] != len(entry["attempted"]):
                raise ValueError("Player ledger differs from attempted rows")
            used["turns"] += audit["player"]["turns"]
        else:
            data, words, articles = prepare(day, directory, folder, scope, live)
            variants, evidence = data["variants"], data["evidence"]
            plan = rounds.plan(journal, words, articles, variants, evidence, **cfg)
            lock(folder / "plan.json", plan)
            ranges = difficulty(words, articles, variants, plan)
            styles = plan["comparison"]["selected"]["styles"]
            selected = tuple(w.model_copy(update={"clue":variants[w.id][styles[w.id]]}) for w in words)
            plays, usage = play_day(folder, day, selected, articles, scope, live, used)
            puzzle = Puzzle(puzzle_id=f"{scope}-{index+1}", news_date=day, grid=data["grid"],
                            words=selected, plays=plays)
            audit = dict(creator=data["diagnostics"], player=usage, predicted_ranges=ranges)
            lock(folder / "audit.json", audit)
            lock(folder / "puzzle.json", puzzle.model_dump(mode="json"))
            entry = rounds.complete(journal, puzzle, articles, variants, evidence, **cfg)
        log.append(summary(entry, audit))
        # Sum the same day subtotals during both initial execution and replay.
        used["neurons"] = sum(r["player"]["neurons"] for r in log)
        save(directory / "improvement.json", dict(scope=scope, rounds=log))
        print(f"{scope} round {index+1} validated, {log[-1]['attempts']} attempts, "
              f"{log[-1]['adjustable']} adjustable, {log[-1]['assignments']} assignments", flush=True)
    final = dict(scope=scope, config=fingerprint(config), rounds=len(log), player=used,
                 frozen=config["learning"]["centers"]["availability"],
                 adaptive=log[-1]["after"]["availability"], shadow=log[-1]["after"]["d07"],
                 journal=fingerprint(read(journal)))
    lock(directory / "final.json", final)
    return final


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--training", action="store_true")
    parser.add_argument("--live", action="store_true")
    args = parser.parse_args()
    if args.training:
        run(RUNS / "training", scope="training", live=args.live)
    else:
        directory = RUNS / "runner-synthetic"
        run(directory, live=args.live)
        for filename in ("improvement.json", "final.json"):
            save(ROOT / "results/jan2/runner" / filename, read(directory / filename))
