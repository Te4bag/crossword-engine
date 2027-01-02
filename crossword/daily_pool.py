"""Candidate-first daily generation. Only optional wording uses a provider."""
import re
from collections import Counter
from functools import lru_cache

from . import (budget, evidence_pool, facts, game, grid, learning, local_pool, news,
               repair41, safeguards, training_build as tb)
from .clue_review import tokens
from .contracts import Word
from .evidence_archive import support_for
from .storage import fingerprint

MAX_GRIDS = 6
MAX_BATCHES = 4
PER_DAY = (MAX_BATCHES, 16000)
STYLES = ("direct", "indirect")
DEPENDENT = re.compile(
    r"\b(?:it|its|this|these|those|he|she|they|his|her|their|them|that same|"
    r"the (?:programme|inquiry|shortlist|event|win|final|film|match|project|case|pair|series))\b"
    r"(?!\s+(?:of|between|against|named|called)\b)", re.I)


def standalone(clue, title):
    """Require the subject of a statistic or claim in the clue itself."""
    if DEPENDENT.search(clue) or re.search(r"\bhit for [A-Z].*reported\b", clue):
        return False
    anchors = tokens(clue) - safeguards.BOILERPLATE
    if not anchors or not any(w.isalpha() for w in anchors):
        return False
    # A partial name and figures alone need a separate participant or event.
    if (safeguards.numbers(clue) or tokens(clue) & safeguards.FEATS
            or re.search(r"\b(?:sales|voting|returns|programme)\b", clue, re.I)):
        names = {w.lower() for w in re.findall(r"\b[A-Z][A-Za-z]+\b", clue)} & anchors
        if not names or not (anchors & tokens(title)):
            return False
        if re.search(r"\b(?:scored|took|wins|voting|returns|sales)\b", clue, re.I):
            rest = re.sub(r"(?:[A-Z][A-Za-z]+ )*____(?: [A-Z][A-Za-z]+)*", "", clue)
            if not (tokens(rest) & tokens(title) & anchors):
                return False
    return True


def catalog_for(articles):
    """Keep reconstructible source masks. Prefer self-contained body wording."""
    if not articles:
        return {}
    sources = {str(a.source.url): a for a in articles}
    catalog, _ = evidence_pool.candidates(articles)
    result = {}
    for ref, row in catalog.items():
        a = sources[row["source"]]
        options = []
        for mask in row["masks"]:
            sentence = a.body[mask["start"]:mask["end"]]
            headline = mask["anchor"] == "headline_blank"
            original = a.source.title if headline else sentence
            clue = mask["clue"]
            if (clue.count("____") != 1 or clue.replace("____", mask["fill"]) != original
                    or mask["fill"].upper() != row["answer"]
                    or not safeguards.contains(sentence, row["answer"])):
                raise ValueError("Unreconstructible source mask")
            if not standalone(clue, a.source.title):
                continue
            # The fixed player interprets each underscore as one missing letter.
            options.append(dict(text=clue.replace("____", "_" * len(row["answer"])),
                                origin="headline" if headline else "body",
                                sentence=mask["sentence"], style="direct"))
        if options:
            ids = tuple(dict.fromkeys(v["sentence"] for v in options))
            option = local_pool.Option(a, row["answer"], row["kind"], ids[:2], 0)
            result[ref] = (option, options)
    return result


def ref_for(option):
    return evidence_pool.identity(option.story, option.answer)


def optional_targets(catalog, seed):
    """Spread the small wording budget across sources, including hidden answers."""
    def priority(item):
        ref, (option, masks) = item
        return (len(option.ids) < 2, masks[0]["origin"] == "headline",
                safeguards.contains(option.article.source.title, option.answer), fingerprint([seed, ref]))
    seen, first, extras = set(), [], []
    for ref, (option, _) in sorted(catalog.items(), key=priority):
        (extras if option.story in seen else first).append(ref)
        seen.add(option.story)
    return (first + extras)[:4 * MAX_BATCHES]


def add_wording(catalog, seed, api, folder):
    """One pass, no reviewer or repair. A failed optional batch ends spending."""
    refs = optional_targets(catalog, seed)
    events = []
    for start in range(0, len(refs), 4):
        keys = refs[start:start+4]
        tasks = {key:(catalog[key][0], STYLES, None) for key in keys}
        req = repair41.make_prompt(tasks)
        path = folder / f"wording-{start//4}.json"
        signature = fingerprint(req)
        if path.exists():
            event = budget.load(path)
            if event["signature"] != signature:
                raise ValueError("Changed optional generation inputs")
        else:
            try:
                replies = api.ask("generate", req)
                tb._verify_response("generate", req[1], replies)
                event = dict(signature=signature, replies=replies)
            except (budget.Stop, RuntimeError, ValueError, OSError) as exc:
                event = dict(signature=signature, stopped=type(exc).__name__, reason=str(exc))
            tb._lock(path, event)
        events.append({k:v for k,v in event.items() if k != "replies"})
        if "stopped" in event:
            break
        for key in keys:
            option, variants = catalog[key]
            accepted = []
            for style in STYLES:
                clue = event["replies"][key][style].strip()
                if not clue or not standalone(clue, option.article.source.title):
                    continue
                n = support_for(option.answer, clue, option.article)
                if n not in option.ids:
                    continue
                clue = re.sub(r"_{2,}", "_" * len(option.answer), clue)
                accepted.append(dict(text=clue, sentence=n, origin="generated", style=style))
            variants[:0] = accepted
    return events


def choices_for(layout, catalog):
    """Cross-entry safety depends on the actual answer set, so check it here."""
    answers = {p.entry.answer for p in layout}
    by_ref = {}
    for p in layout:
        key = ref_for(p.entry)
        options = {}
        for v in catalog[key][1]:
            if not evidence_pool.safe_for_grid(v["text"], answers):
                continue
            options.setdefault(v["style"], v)
        if not options:
            return None
        if len(options) == 2:
            a, b = (tokens(options[s]["text"]) for s in STYLES)
            if a == b or len(a & b) >= .85 * len(a | b):
                del options["indirect"]
        by_ref[key] = options
    return by_ref


def materialize(layout, catalog):
    board, entries = grid.render(layout)
    choices = choices_for(layout, catalog)
    words, variants, evidence, origins = [], {}, {}, {}
    for k, p in entries.items():
        o = p.entry
        values = choices[ref_for(o)]
        variants[k] = {s:v["text"] for s,v in values.items()}
        index = facts.sentences(o.article)
        evidence[k] = list(dict.fromkeys(index[v["sentence"]][2] for v in values.values()))
        origins[k] = {s:dict(origin=v["origin"], sentence=v["sentence"]) for s,v in values.items()}
        words.append(Word(id=k, row=p.row+1, col=p.col+1, direction="down" if p.down else "across",
                          answer=o.answer, clue=next(iter(variants[k].values())),
                          source=o.article.source, topic=o.article.topic))
    return dict(grid=board, words=tuple(words), variants=variants, evidence=evidence, origins=origins)


def diverse(draws):
    """Greedy coverage of answer sets and per-persona availability, before scoring."""
    selected = []
    while draws and len(selected) < MAX_GRIDS:
        def priority(d):
            difference = min((len(d["answers"] - s["answers"]) for s in selected), default=0)
            separation = min((sum(abs(a-b) for a,b in zip(d["access"], s["access"]))
                              for s in selected), default=0)
            return (difference + separation, difference, d["quality"])
        winner = max(draws, key=priority)
        selected.append(winner)
        draws.remove(winner)
    return [s["candidate"] for s in selected]


def construct(catalog, articles, seed):
    options = [o for o, _ in catalog.values()]
    searches, draws, seen = [], [], set()
    if len({o.answer for o in options}) < 8:
        return [], searches

    @lru_cache(None)
    def access(o):
        return tuple(learning.access(o, articles, p)["available"] for p in game.LIMITS)

    @lru_cache(None)
    def headline(o):
        return catalog[ref_for(o)][1][0]["origin"] == "headline"

    # A word leaked by every available clue for another entry can never be
    # added to that partial grid. Prune before exploring all its placements.
    exposed = {o:tuple(frozenset(re.findall(r"\b[A-Z]{3,9}\b", v["text"].upper()))
                       for v in variants) for o, variants in catalog.values()}

    def compatible(layout, option):
        entries = [p.entry for p in layout] + [option]
        answers = {o.answer for o in entries}
        return all(any(words.isdisjoint(answers) for words in exposed[o]) for o in entries)

    # Eliminate universally exposed words before trying to satisfy preferences.
    options = [o for o in options if len({other.answer for other in options
               if any(o.answer not in words for words in exposed[other])}) >= 8]

    # Vary the search order without altering the creator's utility function.
    # Include one highly visible draw, then favour less saturated packs.
    for i, target in enumerate(("mixed", "body", *game.LIMITS, "visible", "mixed", "body",
                                *game.LIMITS, "mixed")):
        def order(o):
            if target == "body":
                return (sum(access(o)), headline(o))
            if target == "visible":
                return (-sum(access(o)), headline(o))
            if target in game.LIMITS:
                return (not access(o)[tuple(game.LIMITS).index(target)], sum(access(o)), headline(o))
            return (headline(o),)
        # Try the preferred mix first. Later draws relax quotas and allow
        # one repeated source only for demonstrably separate facts.
        strict = i in (0, 2, 4, 6)
        repeat = not strict and (i >= 7 or not draws)
        record = dict(seed=seed+i, target=target, mix=strict, separate_facts=repeat)
        searches.append(record)
        try:
            layout = grid.arrange(options, seed+i, max_nodes=tb.MAX_NODES, compatible=compatible,
                                  preference=order, require_mix=strict,
                                  distinct_facts=local_pool.separate if repeat else None)
        except grid.SearchLimit:
            record["result"] = "limit"
            continue
        except ValueError as exc:
            if not str(exc).startswith("No legal eight-story"):
                raise
            record["result"] = "exhausted"
            continue
        answers = frozenset(p.entry.answer for p in layout)
        record["answers"] = sorted(answers)
        if answers in seen:
            record["result"] = "duplicate"
            continue
        seen.add(answers)
        record["result"] = "eligible"
        candidate = materialize(layout, catalog)
        counts = Counter(p.entry.article.topic for p in layout)
        access_counts = tuple(map(sum, zip(*(access(p.entry) for p in layout))))
        headline_count = sum(v.get("direct", {}).get("origin") == "headline"
                             for v in candidate["origins"].values())
        crossings = sum(map(len, answers)) - len(grid.occupied(layout))
        quality = (len({p.entry.story for p in layout}), sum(min(counts[t], 2) for t in grid.TOPICS),
                   len({p.entry.kind for p in layout}), -headline_count, crossings,
                   sum(len(v) == 2 for v in candidate["variants"].values()))
        draws.append(dict(candidate=candidate, answers=answers, access=access_counts, quality=quality))
        if len({o.answer for o in options}) == 8:
            break
    return diverse(draws), searches


def build(day, directory, *, seed, live=False):
    """Use at most one same-day expansion. Never expand based on predicted scores."""
    if day not in tb.TRAINING_DAYS:
        raise ValueError("Outside the five training dates")
    root = directory / "creator"
    folder = root / day.isoformat()
    tb._lock(folder / "pool-config.json", dict(day=day.isoformat(), seed=seed, limits=PER_DAY,
             generator=repair41.PROMPT, max_grids=MAX_GRIDS, max_nodes=tb.MAX_NODES))
    api = tb._client(day, root, live)
    api.limits = {d.isoformat():PER_DAY for d in tb.TRAINING_DAYS}
    articles, history, events = [], [], []
    approved = {}
    for offset in (0, 7):
        articles = news.distinct(articles + list(tb._collect(day, folder, offset, live)))
        if any(a.source.published_date != day for a in articles):
            raise ValueError("Unexpected date in training corpus")
        catalog = catalog_for(articles)
        tb._lock(folder / f"inputs-{offset}.json", dict(
            corpus=fingerprint([a.model_dump(mode="json") for a in articles]),
            candidates={key:v for key, (_, v) in catalog.items()}))
        if len({o.answer for o,_ in catalog.values()}) >= 8 and not events:
            events = add_wording(catalog, seed, api, folder)
            approved = {ref:[v for v in variants if v["origin"] == "generated"]
                        for ref, (_, variants) in catalog.items()}
        elif events:
            for ref, (o, variants) in catalog.items():
                variants[:0] = [v for v in approved.get(ref, []) if v["sentence"] in o.ids]
        candidates, searches = construct(catalog, articles, seed)
        history.append(dict(offset=offset, candidates=len(catalog), searches=searches))
        if candidates:
            calls = [r for r in budget.ledger(root) if r["phase"] == day.isoformat()]
            diagnostics = dict(articles=len(articles), pool=len(catalog), expanded=bool(offset),
                               searches=history, optional=events, requests=len(calls),
                               tokens=sum(map(budget.charge, calls)))
            return dict(articles=tuple(articles), candidates=candidates, diagnostics=diagnostics)
    raise budget.Stop("no_grid", "No complete eligible crossword after one same-day expansion")
