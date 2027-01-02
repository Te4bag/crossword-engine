"""Bounded creation for an authorized training run. No player or model updates."""
from copy import deepcopy
from datetime import date
from pathlib import Path

import check_puzzle

from . import budget, clue_review, development, grid, local_pool, news, repair41, safeguards
from .contracts import Word
from .jan2 import FORMAT
from .news import TRAINING_DAYS
from .normalization import STYLES
from .storage import RUNS, fingerprint, save

MAX_NODES = 35000
PER_DAY = (16, 32000)


def _lock(path, data):
    """Replaying a checkpoint requires the same inputs, prompts and decisions."""
    if path.exists():
        if fingerprint(budget.load(path)) != fingerprint(data):
            raise ValueError(f"Changed creator checkpoint: {path.name}")
    else:
        save(path, data)


def _collect(day, directory, offset, live):
    path = directory / ("expansion.json" if offset else "initial.json")
    if not path.exists():
        if not live:
            raise budget.Stop("unavailable", "Missing offline news snapshot")
        items = news.AllIndia().collect_training(day, directory, offset=offset)
        save(path, news.snapshot(items))
    articles = news.replay(path, day)
    if any(a.source.url.host != "allindia.news" for a in articles):
        raise ValueError("Unexpected publisher in training snapshot")
    return articles


def _qualification():
    return sorted([r for name in ("jan2", "jan2fresh") for r in budget.ledger(RUNS / name)],
                  key=lambda r:r["started"])


def _reserve(day):
    remaining = len(TRAINING_DAYS) - TRAINING_DAYS.index(day) - 1
    return tuple(remaining * cap for cap in PER_DAY)


def _verify_response(kind, fmt, data):
    """Malformed first responses cannot fund a repair, mask or another request."""
    fields = fmt["json_schema"]["schema"]["properties"]
    if not isinstance(data, dict) or set(data) != set(fields):
        raise ValueError("Malformed creator response IDs")
    for k, row in data.items():
        if not isinstance(row, dict) or set(row) != set(fields[k]["properties"]):
            raise ValueError("Malformed creator response fields")
        if kind == "review":
            if (type(row["unique"]) is not bool
                    or row["support"] not in ("grounded", "outside", "conflict", "role")
                    or not all(isinstance(row[s], str) and row[s].strip()
                               for s in ("rival", "exclusion"))):
                raise ValueError("Malformed clue review")
        elif not all(isinstance(v, str) for v in row.values()):
            raise ValueError("Malformed generated clue")


class Creator(budget.Client):
    """First-response ledger shared by all five dates. Preserve subsequent dates' caps."""
    def ask(self, kind, request):
        prompt, fmt = request
        if kind == "review":
            prompt = [dict(prompt[0], content=prompt[0]["content"] + FORMAT), *prompt[1:]]
        if self.live:
            previous = self.previous() + budget.ledger(self.directory)
            if any(r.get("error") == "pending" for r in previous):
                raise RuntimeError("Unresolved creator request. Refusing to reroll.")
            if previous:
                counters = previous[-1].get("limits", {})
                if (counters.get("rpd") != 100 or counters.get("tpm") != 8000
                        or "requests_left" not in counters):
                    raise RuntimeError("Missing or changed Groq limits")
        try:
            result = super().ask(kind, (prompt, fmt))
        except budget.Stop as exc:
            # The development screens preserve rejected variants. Here a blocked call
            # must halt the entire job before its siblings can trigger new spending.
            raise RuntimeError(f"Creator {exc.category}: {exc}") from exc
        _verify_response(kind, fmt, result)
        return result


def _client(day, directory, live):
    return Creator(day.isoformat(), live, directory=directory, previous=_qualification,
                   limits={d.isoformat():PER_DAY for d in TRAINING_DAYS}, protected=_reserve(day))


def _key(option):
    return option.story, option.answer


def _prepare(layout, reviewed):
    board, positions = grid.render(layout)
    options = {k:p.entry for k,p in positions.items()}
    rows = {}
    for k, p in positions.items():
        o = p.entry
        row = deepcopy(reviewed.get(_key(o), dict(source=o.story, answer=o.answer, kind=o.kind,
                       topic=o.article.topic, ids=list(o.ids), evidence=o.evidence,
                       variants={}, original={})))
        row.update(row=p.row+1, col=p.col+1, down=p.down)
        rows[k] = row
    return board, options, rows


def _replacements(options, rows, corpus, api):
    """Generate only unseen entries. The first build owns the entire repair pass."""
    missing = [k for k,r in rows.items() if not r["variants"]]
    for i in range(0, len(missing), 4):
        tasks = {k:(options[k], STYLES, None) for k in missing[i:i+4]}
        repair41.generate(api, tasks, rows)
    repair41.review(api, options, rows, defer_pair_check=True)
    return safeguards.finish_reviewed(rows, corpus, options)


def _best_reviewed(pool, corpus, reviewed, seed):
    """Prefer more adjustable entries among already reviewed, complete layouts.

    Each answer set needs screening once. Geometry cannot alter eligibility or
    variant count. Seeded order breaks ties. Never purchase clues to improve this.
    """
    available = [o for o in pool if _key(o) in reviewed]
    if len(available) < 8:
        return None
    seen, best, best_count = set(), None, -1

    def consider(layout):
        nonlocal best, best_count
        keys = frozenset(_key(p.entry) for p in layout)
        if keys in seen:
            return False
        seen.add(keys)
        _, _, rows = _prepare(layout, reviewed)
        choices = safeguards.screen_grid(rows, corpus)["choices"]
        count = sum(len(v) == 2 for v in choices.values())
        if all(choices.values()) and count > best_count:
            best, best_count = layout, count
        return best_count == 8

    try:
        return grid.arrange(available, seed, max_nodes=MAX_NODES, eligible=consider)
    except (grid.SearchLimit, ValueError) as exc:
        if isinstance(exc, ValueError) and not str(exc).startswith("No legal eight-story"):
            raise
        if best is None:
            return None
        top, left, height, width = grid.bounds(best)
        return tuple(grid.Placement(p.entry, p.row-top+(grid.SIZE-height)//2,
                                    p.col-left+(grid.SIZE-width)//2, p.down) for p in best)


def _validate(board, rows, variants, sources, day):
    words = tuple(Word(id=k, direction="down" if r["down"] else "across",
                       row=r["row"], col=r["col"], answer=r["answer"], topic=r["topic"],
                       source=sources[r["source"]].source, clue=next(iter(variants[k].values())))
                  for k, r in rows.items())
    errors = check_puzzle.check(dict(grid=board, puzzle_id="preplay", news_date=day.isoformat(),
        words=[w.model_dump(mode="json") for w in words],
        plays=[dict(persona=p, attempts=[], gave_up=False, words_solved=0) for p in check_puzzle.LIMIT]))
    if errors:
        raise ValueError(errors)
    return words


def build(day: date, directory: Path, *, seed: int, live: bool = False):
    if day not in TRAINING_DAYS:
        raise ValueError("Outside the five training dates")
    root = directory / "creator"
    folder = root / day.isoformat()
    _lock(folder / "config.json", dict(day=day.isoformat(), seed=seed, budget=PER_DAY,
          creator=development.ROLES["creator"], generator=repair41.PROMPT,
          reviewer=clue_review.PROMPT + FORMAT, max_nodes=MAX_NODES))
    api = _client(day, root, live)
    corpus = news.distinct(_collect(day, folder, 0, live))
    reviewed, failed, repairs = {}, set(), []
    expanded = False
    attempt = 0
    while True:
        if any(a.source.published_date != day for a in corpus):
            raise ValueError("Unexpected date in training corpus")
        corpus_hash = fingerprint([a.model_dump(mode="json") for a in corpus])
        pool = local_pool.shortlist(corpus)
        remaining = [o for o in pool if _key(o) not in failed]
        try:
            layout = grid.arrange(remaining, seed, max_nodes=MAX_NODES)
        except ValueError as exc:
            if expanded:
                raise budget.Stop("no_grid", "No legal grid after the single expansion") from exc
            corpus = news.distinct(corpus + _collect(day, folder, 7, live))
            expanded = True
            continue
        board, options, rows = _prepare(layout, reviewed)
        attempt += 1
        _lock(folder / f"layout-{attempt}.json", dict(grid=board, rows=rows,
              order=list(options), corpus=corpus_hash, expanded=expanded))
        if not reviewed:
            result = safeguards.build(options, rows, corpus, api)
            repairs = result["repairs"]
        else:
            result = _replacements(options, rows, corpus, api)
        _lock(folder / f"screen-{attempt}.json", result)
        if any(v["status"] == "unavailable" for row in result["trace"].values()
               for v in row["variants"].values()):
            raise budget.Stop("unavailable", "Incomplete generation or review. No replacement.")
        reviewed.update({_key(o):result["rows"][k] for k,o in options.items()})
        holes = {_key(options[k]) for k, v in result["choices"].items() if not v}
        if len(reviewed) > 8:
            alternative = _best_reviewed(pool, corpus, reviewed, seed)
            if alternative:
                other_board, other_options, other_rows = _prepare(alternative, reviewed)
                other = safeguards.finish_reviewed(other_rows, corpus, other_options)
                if holes or sum(map(len, other["choices"].values())) > sum(map(len, result["choices"].values())):
                    board, options, result = other_board, other_options, other
                break
        if not holes:
            break
        # Each unsuccessful iteration permanently removes at least one entry
        # from future inference. Existing rows may still combine without leaks.
        failed.update(holes)

    sources = {str(a.source.url):a for a in corpus}
    rows, variants = result["rows"], result["choices"]
    words = _validate(board, rows, variants, sources, day)
    evidence = {k:r["evidence"] for k,r in rows.items()}
    masks = []
    for k, trace in result["trace"].items():
        if trace["origin"] == "mask":
            masks.append(k)
            mask = trace["fallback"]
            evidence[k] = [sources[rows[k]["source"]].body[mask["start"]:mask["end"]]]
    calls = [r for r in budget.ledger(root) if r["phase"] == day.isoformat()]
    adjustable = sum(len(v) == 2 for v in variants.values())
    diagnostics = dict(articles=len(corpus), pool=len(pool), corpus=corpus_hash, expanded=expanded,
                       layouts=attempt, repairs=repairs, masks=masks, adjustable=adjustable,
                       fixed=8-adjustable, assignments=2**adjustable, requests=len(calls),
                       tokens=sum(map(budget.charge, calls)))
    _lock(folder / "selection.json", dict(grid=board, rows=rows, trace=result["trace"],
          choices=variants, evidence=evidence, diagnostics=diagnostics))
    return dict(grid=board, words=words, articles=tuple(corpus), variants=variants,
                evidence=evidence, diagnostics=diagnostics)
