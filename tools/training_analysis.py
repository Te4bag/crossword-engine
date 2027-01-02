"""Post-run accounting only. Read the locked official journal, never request play or fit."""
from collections import Counter
from datetime import datetime
from hashlib import sha256
from itertools import combinations
import json
from math import log
from statistics import fmean
from pathlib import Path
import sys
import re

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import check_puzzle
from crossword import baseline, budget, daily_pool, development, game, inference, learning, news
from crossword import pool_selection, repair41, runner
from crossword.contracts import IST, Word, Article, Puzzle
from crossword.storage import ROOT, RUNS, fingerprint, save

RUN = RUNS / "training"
OUT = ROOT / "results/training"
read = budget.load
PEOPLE = tuple(game.LIMITS)


def publish(name, data):
    path = OUT / name
    if path.exists():
        if fingerprint(read(path)) != fingerprint(data):
            raise ValueError(f"Changed published output {name}")
    else:
        save(path, data)


def summarize(rows):
    if not rows:
        return None
    result = dict(n=len(rows), solved=sum(r["correct"] for r in rows),
                  actual=fmean(r["correct"] for r in rows))
    for label in ("initial", "adaptive"):
        pairs = [(r[label], int(r["correct"])) for r in rows]
        result[label] = dict(mean=fmean(p for p,y in pairs),
                             brier=fmean((p-y)**2 for p,y in pairs),
                             log_loss=fmean(-log(p if y else 1-p) for p,y in pairs))
    return result


def calibration(rows):
    bins = []
    for index in range(5):
        group = [r for r in rows if min(4, int(5*r["adaptive"])) == index]
        bins.append(dict(lower=index/5, upper=(index+1)/5, observed=summarize(group)))
    return dict(overall=summarize(rows), after_first=summarize([r for r in rows if r["round"] > 1]),
                available=summarize([r for r in rows if r["available"]]),
                absent=summarize([r for r in rows if not r["available"]]),
                by_origin={key:summarize([r for r in rows if r["origin"] == key])
                           for key in ("headline","body","generated")},
                by_headline={str(visible):summarize([r for r in rows if r["headline_visible"] == visible])
                             for visible in (True,False)},
                passes=sum(not r["guess"] for r in rows),
                wrong_length=sum(bool(r["guess"]) and len(r["guess"]) != len(r["answer"]) for r in rows),
                conflicts_with_crossing=sum(len(r["guess"]) == len(r["answer"]) and
                    not re.fullmatch(r["pattern"].replace("_","."),r["guess"]) for r in rows),
                personas={p:summarize([r for r in rows if r["persona"] == p]) for p in PEOPLE},
                by_adaptive_probability=bins)


def metering(records):
    return dict(requests=len(records),
                errors=Counter(r["error"] for r in records if r.get("error")),
                reported_usage=sum(r.get("total_tokens") is not None for r in records),
                **{key:sum(r.get(key) or 0 for r in records) for key in
                   ("prompt_tokens","completion_tokens","total_tokens","reasoning_tokens","seconds","neurons")})


def score_summary(games):
    return dict(games=len(games), solved=sum(r["score"] for r in games),
                hits=sum(r["hit"] for r in games), gave_up=sum(r["gave_up"] for r in games),
                low=sum(r["score"] < 5 for r in games), high=sum(r["score"] > 6 for r in games),
                mean_score=fmean(r["score"] for r in games),
                mean_distance=fmean(r["distance"] for r in games),
                **{label:dict(mean=fmean(r[label] for r in games),
                              mae=fmean(abs(r[label]-r["score"]) for r in games),
                              expected_hits=sum(r[label+"_hit"] for r in games),
                              expected_give_ups=sum(r[label+"_give_up"] for r in games),
                              expected_distance=fmean(r[label+"_distance"] for r in games))
                   for label in ("adaptive","initial")})


def difficulty(candidates, readings, seed, entry, initial):
    """Forecast the played action under the original weights on the same pack."""
    selected = entry["comparison"]["selected"]
    ranked = pool_selection.ranked(candidates, readings, initial, seed)
    original = next(r for r in ranked if r["grid_id"] == selected["grid_id"]
                    and r["styles"] == selected["styles"])
    frozen = entry["comparison"]["frozen"]["under_own_model"]
    assert (frozen["grid_id"], frozen["styles"]) == (ranked[0]["grid_id"], ranked[0]["styles"])
    games = []
    for persona in PEOPLE:
        score = entry["scores"][persona]
        row = dict(round=entry["round"], persona=persona, **score, hit=score["distance"] == 0)
        for name, model in (("initial", original), ("adaptive", selected)):
            predicted = model["readers"][persona]
            row[name] = predicted["expected_score"]
            for metric in ("hit","give_up","distance"):
                row[name+"_"+metric] = predicted[metric]
        games.append(row)
    return games


def diversity(entry, report, data):
    comparison = entry["comparison"]
    candidates = comparison["candidates"]
    chosen = comparison["adaptive"]
    chosen_grid = next(g for g in candidates if g["grid_id"] == chosen["grid_id"])
    answer_sets = [set(g["answers"]) for g in candidates]
    distances = [len(a-b) for a,b in combinations(answer_sets,2)]
    vectors = [tuple(g["available"][p] for p in PEOPLE) for g in candidates]
    words = [w for g in data["candidates"] for w in g["words"]]
    origins = Counter(v["origin"] for g in data["candidates"] for pair in g["origins"].values()
                      for v in pair.values())
    frozen = comparison["frozen"]
    return dict(articles=data["diagnostics"]["articles"], candidates=data["diagnostics"]["pool"],
                expanded=data["diagnostics"]["expanded"], searches=len(data["diagnostics"]["searches"]),
                grids=len(candidates), distinct_answers=len(set.union(*answer_sets)),
                distinct_sources=len({w["source"]["url"] for w in words}),
                mean_replaced=fmean(distances) if distances else None, availability_vectors=len(set(vectors)),
                available_range=[[min(values),max(values)] for values in zip(*vectors)],
                selected_available=[chosen_grid["available"][p] for p in PEOPLE],
                selected_headline=chosen_grid["headline_visible"], selected_sources=chosen_grid["sources"],
                pool_adjustable=[g["adjustable"] for g in candidates],
                selected_adjustable=comparison["adjustable"], assignments=comparison["pool_assignments"],
                selected_assignments=comparison["assignments"], origins=origins,
                selected_origins=Counter(chosen["origins"].values()), styles=Counter(chosen["styles"].values()),
                ranges=[comparison["ranges"][p]["expected_score"] for p in PEOPLE],
                frozen=frozen["selection"]["grid_id"], adaptive=chosen["grid_id"],
                frozen_difference=frozen["changes"], last_update=report["learning_effect"],
                previous_difference=comparison["previous"]["changes"],
                predicted_gain=frozen["predicted_gain"], objective=chosen["objective"],
                frozen_objective_under_adaptive=frozen["under_current_model"]["objective"])


def creator_prompts(day, calls, prompts):
    folder = RUN / "creator" / day.isoformat()
    articles = []
    for offset, filename in ((0,"initial.json"), (7,"expansion.json")):
        if not (folder/filename).exists():
            break
        articles = news.distinct(articles + news.replay(folder/filename, day))
        catalog = daily_pool.catalog_for(articles)
        if len({o.answer for o, _ in catalog.values()}) >= 8:
            break
    keys = daily_pool.optional_targets(catalog, runner.SEED)
    for i in range(0, len(keys), 4):
        path = folder / f"wording-{i//4}.json"
        if not path.exists():
            break
        tasks = {k:(catalog[k][0], daily_pool.STYLES, None) for k in keys[i:i+4]}
        messages, fmt = repair41.make_prompt(tasks)
        assert fingerprint([messages, fmt]) == read(path)["signature"]
        provider, model, options = development.ROLES["creator"]
        options = dict(options, response_format=fmt)
        signature = fingerprint([provider, model, messages, options, inference.TEMPERATURE, 1600])
        if any(r["signature"] == signature for r in calls):
            prompts[signature] = dict(date=day.isoformat(), provider=provider, model=model,
                                      messages=messages, options=options, max_tokens=1600)
    assert all(r["signature"] in prompts for r in calls)


def observed(entry, folder, puzzle, articles, initial, prompts):
    """Verify every request signature, stopping rule and prediction on the actual play path."""
    rows, records = [], []
    words = {w.id:w for w in puzzle.words}
    features = {(r["persona"],r["word"]):r for r in entry["attempted"]}
    for play in puzzle.plays:
        prompts_for_persona = []
        def response(view):
            number = len(prompts_for_persona) + 1
            rec = read(folder / play.persona / f"{number}.json")
            messages = game.unlabelled_player_messages(view, puzzle.news_date)
            assert rec["signature"] == baseline.request_signature(messages) and not rec["error"]
            prompts[rec["signature"]] = dict(date=entry["day"], provider="cloudflare",
                model=development.PLAYER, messages=messages, options=baseline.OPTIONS,
                max_tokens=inference.MAX_TOKENS)
            prompts_for_persona.append(rec)
            return rec["guess"]
        actual, trace = game.play(puzzle.words, articles, play.persona, runner.SEED, response)
        assert actual == play
        records.extend(prompts_for_persona)
        for step in trace:
            w = words[step["word"]]
            x = features[play.persona,w.id]
            assert x["correct"] == step["correct"] and x["pattern"] == step["pattern"]
            rows.append(dict(round=entry["round"], **x, guess=step["guess"], answer=w.answer,
                             clue=w.clue, url=str(w.source.url), streak=step["streak"],
                             origin=entry["comparison"]["adaptive"]["origins"][w.answer],
                             adaptive=learning.predict(entry["before"]["availability"], x),
                             initial=learning.predict(initial, x)))
    assert len(rows) == len(features)
    assert abs(summarize(rows)["adaptive"]["brier"]-entry["pre_update_losses"]["availability"]["brier"]) < 1e-10
    return rows, records


def main():
    freeze = read(OUT / "freeze.json")
    cfg, final, journal, logs = [read(RUN / (n+".json")) for n in ("config","final","journal","improvement")]
    assert freeze["config_digest"] == fingerprint(cfg) == final["config"]
    assert fingerprint(runner.configuration("training",news.TRAINING_DAYS)) == final["config"]
    assert sha256((OUT/"source.zip").read_bytes()).hexdigest() == freeze["source_zip_sha256"]
    assert fingerprint(journal) == final["journal"] and journal["pending"] is None
    assert len(journal["rounds"]) == final["rounds"] == 5
    assert final["frozen"] == cfg["learning"]["centers"]["availability"]
    assert final["adaptive"] == journal["rounds"][-1]["after"]["availability"]
    all_calls = budget.ledger(RUN/"creator")
    all_rows, all_games, all_players, report, prompts = [], [], [], [], {}
    start = (RUN/"config.json").stat().st_mtime
    last = start
    previous = cfg["learning"]["centers"]
    for n,(entry,detail) in enumerate(zip(journal["rounds"],logs["rounds"],strict=True),1):
        assert entry["round"] == n and entry["before"] == previous
        assert entry["day"] == detail["day"] == cfg["dates"][n-1]
        previous = entry["after"]
        folder = RUN/"dates"/entry["day"]
        raw = read(folder/"puzzle.json")
        assert check_puzzle.check(raw) == [] and fingerprint(raw) == entry["puzzle_hash"]
        puzzle = Puzzle.model_validate(raw)
        build = read(folder/"build.json")
        data = build["data"]
        assert build["hash"] == fingerprint(data)
        articles = tuple(Article.model_validate(a) for a in data["articles"])
        pool = [dict(g,words=tuple(Word.model_validate(w) for w in g["words"])) for g in data["candidates"]]
        assert pool_selection.signature(pool, articles) == entry["pool_hash"] == detail["pool_hash"]
        assert {w.answer:w.clue for w in puzzle.words} == entry["comparison"]["adaptive"]["clues"]
        games = difficulty(pool, articles, runner.SEED, entry, final["frozen"])
        rows, players = observed(entry, folder, puzzle, articles, final["frozen"], prompts)
        creator = [r for r in all_calls if r["phase"] == entry["day"]]
        creator_prompts(puzzle.news_date, creator, prompts)
        assert len(creator) == detail["creator"]["requests"]
        assert len(players) == detail["player"]["turns"]
        all_games.extend(games)
        all_rows.extend(rows)
        all_players.extend(players)
        assert len(all_rows) == detail["cumulative_attempts"]
        end = (folder/"puzzle.json").stat().st_mtime
        usage_events = detail["creator"]["optional"]
        attempts = [v for r in detail["creator"]["searches"] for v in r["searches"]]
        report.append(dict(round=n, day=entry["day"], games=games, attempts=summarize(rows),
                           pool=diversity(entry,detail,data), creator=metering(creator),
                           player=metering(players), elapsed_to_puzzle=end-last,
                           optional_stops=[ev for ev in usage_events if "stopped" in ev],
                           draw_results=Counter(v["result"] for v in attempts),
                           weights=entry["after"]["availability"]))
        last = end
        publish(f"puzzles/round-{n}.json",raw)
    end = (RUN/"final.json").stat().st_mtime
    assert len(all_players) == final["player"]["turns"]
    usage = dict(creator=metering(all_calls), player=metering(all_players),
                 creator_last_headers=all_calls[-1]["limits"] if all_calls else {},
                 player_estimates=sum(r["player"]["estimated"] for r in logs["rounds"]),
                 start=datetime.fromtimestamp(start, IST).isoformat(),
                 end=datetime.fromtimestamp(end, IST).isoformat(), elapsed=end-start)
    result = dict(rounds=report, attempts=calibration(all_rows), usage=usage, personas=PEOPLE,
                  games=score_summary(all_games), after_first=score_summary(all_games[3:]),
                  by_persona={p:score_summary([g for g in all_games if g["persona"]==p]) for p in PEOPLE},
                  verified_requests=len(all_players)+len(all_calls), unique_signatures=len(prompts))
    path = RUNS/"training-prompts.json"
    archive = dict(temperature=cfg["temperature"], prompts=prompts)
    if path.exists():
        assert fingerprint(read(path)) == fingerprint(archive)
    else:
        save(path, archive)
    result["prompt_digest"] = fingerprint(archive)
    publish("analysis.json",result)
    publish("attempts.json",all_rows)
    publish("improvement.json",logs)
    publish("final.json",final)
    print("PASS 5 puzzles, 5 updates, configuration, pools, attempt order and request signatures")
    print(json.dumps(usage,indent=2))


if __name__ == "__main__":
    main()
