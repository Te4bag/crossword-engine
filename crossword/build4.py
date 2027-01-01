"""Bounded Batch 4a development builds. The reports contain no player observations."""
import argparse
import random
from collections import Counter
from urllib.error import URLError

from . import facts, grid
from .audit4 import SEEDS, lock, review, usage
from .budget import RUN, OUT, Client, Stop, load
from .news import DEV_DAY, AllIndia, distinct, replay, snapshot
from .storage import save

MAX_NODES = 35000


def expand(live):
    path = RUN / "expansion.json"
    if not path.exists():
        if not live:
            raise Stop("unavailable", "Expansion not cached")
        try:
            articles = AllIndia().collect(DEV_DAY, offset=7)
        except (URLError, OSError, ValueError) as exc:
            raise Stop("infrastructure", type(exc).__name__) from exc
        save(path, snapshot(articles))
    return replay(path, DEV_DAY)


def chunks(items, size):
    for i in range(0, len(items), size):
        yield items[i:i + size]


def url(a):
    return str(a.source.url)


class Build:
    def __init__(self, client, seed):
        self.client = client
        self.seed = seed
        self.pool = {}
        self.rows = []
        self.events = []
        self.articles = []
        self.repaired = set()
        self.expanded = False
        self.verdicts = {}
        self.blocked = set()
        self.selected = []
        self.board = []

    def generate(self, articles, stage, feedback=None):
        if any(a.source.published_date != DEV_DAY for a in articles):
            raise ValueError("Wrong development day")
        if stage != "repair":
            self.articles.extend(articles)
        try:
            data = self.client.ask(stage, facts.propose(articles, feedback))
            if not isinstance(data, dict) or set(data) != {f"s{i+1}" for i in range(len(articles))}:
                raise Stop("malformed", "Missing or extra story")
            parsed = [facts.parse_story(a, data[f"s{i+1}"]) for i, a in enumerate(articles)]
        except (ValueError, Stop) as exc:
            if isinstance(exc, Stop) and exc.category in ("budget", "unavailable"):
                raise
            self.blocked.update(url(a) for a in articles)
            self.events.append(dict(stage=stage, sources=[url(a) for a in articles],
                                    status=getattr(exc, "category", "malformed"), reason=str(exc)))
            return
        for a, objects in zip(articles, parsed, strict=True):
            if not objects:
                self.events.append(dict(stage=stage, source=url(a), status="abstain"))
            for raw, pair, reason in objects:
                row = dict(stage=stage, topic=a.topic, source=url(a), **raw)
                if pair is None:
                    row.update(status="structural", reason=reason)
                elif pair.key in self.pool:
                    row.update(status="duplicate", reason="Previously proposed pair")
                else:
                    self.pool[pair.key] = pair
                    row.update(status="unreviewed", key=pair.key, spans=pair.spans, flags=pair.flags)
                self.rows.append(row)

    def viable(self):
        return [p for k, p in self.pool.items() if k not in self.verdicts
                or self.verdicts[k].get("verdict") == "pass"]

    def next_repair(self):
        if len(self.repaired) >= 3:
            return None
        sources = {p.entry.story for p in self.viable()} | self.blocked | self.repaired
        counts = Counter(a.topic for a in self.articles if url(a) in {p.entry.story for p in self.viable()})
        return min((a for a in self.articles if url(a) not in sources),
                   key=lambda a: counts[a.topic], default=None)

    def recover(self):
        article = self.next_repair()
        if article:
            source = url(article)
            self.repaired.add(source)
            feedback = [dict(answer=r["answer"], direct=r["direct"], indirect=r["indirect"],
                             reason=r.get("reason") or self.verdicts.get(r.get("key"), {}))
                        for r in self.rows if r["source"] == source]
            self.generate([article], "repair", feedback or ["No candidates returned"])
            return True
        if self.expanded:
            return False
        self.expanded = True
        additional = distinct(self.articles + expand(self.client.live))[len(self.articles):]
        counts = Counter(a.topic for a in self.articles if url(a) in {p.entry.story for p in self.viable()})
        additional.sort(key=lambda a: counts[a.topic])
        for group in chunks(additional[:4], 2):
            self.generate(group, "expansion")
        self.events.append(dict(stage="expansion", status="examined", new=min(4, len(additional))))
        return bool(additional)

    def inspect(self, pairs):
        needed = []
        for p in pairs:
            path = RUN / "reviews" / (p.key + ".json")
            if path.exists():
                self.verdicts[p.key] = load(path)
                if "verdict" not in self.verdicts[p.key]:
                    self.blocked.add(p.entry.story)
            else:
                needed.append(p)
        for batch in chunks(needed, 3):
            try:
                result = review(self.client, batch)
            except Stop as exc:
                if exc.category in ("budget", "unavailable"):
                    raise
                result = {p.key: dict(status=exc.category, reason=str(exc)) for p in batch}
            for p in batch:
                verdict = result[p.key]
                self.verdicts[p.key] = verdict
                if "verdict" not in verdict:
                    self.blocked.add(p.entry.story)
                cache = RUN / "reviews" / (p.key + ".json")
                if not cache.exists():
                    save(cache, verdict)
            # If a pair fails, search for a feasible replacement before reviewing more.
            if any(v.get("verdict") != "pass" for v in result.values()):
                break

    def search(self):
        by_entry = {id(p.entry): p for p in self.viable()}
        try:
            layout = grid.arrange([p.entry for p in by_entry.values()], self.seed, max_nodes=MAX_NODES)
        except grid.SearchLimit as exc:
            raise Stop("search_limit", str(exc)) from exc
        except ValueError:
            return None, []
        return layout, [by_entry[id(place.entry)] for place in layout]

    def solve(self, articles):
        ordered = list(articles)
        random.Random(self.seed).shuffle(ordered)
        for group in chunks(ordered, 2):
            self.generate(group, "initial")
        while True:
            layout, chosen = self.search()
            if not layout:
                if self.recover():
                    continue
                raise Stop("no_grid", "No feasible grid within recovery bounds")
            pending = [p for p in chosen if p.key not in self.verdicts]
            if not pending:
                if not all(self.verdicts[p.key].get("verdict") == "pass" for p in chosen):
                    raise AssertionError("Unapproved pair in final layout")
                self.board, numbered = grid.render(layout)
                keys = {id(p.entry): p.key for p in chosen}
                self.selected = [dict(word=word, key=keys[id(p.entry)], answer=p.entry.answer,
                                      row=p.row+1, col=p.col+1, down=p.down)
                                 for word, p in numbered.items()]
                return
            self.events.append(dict(stage="grid", status="provisional", keys=[p.key for p in chosen]))
            self.inspect(pending)

    def result(self, status, reason):
        for r in self.rows:
            verdict = self.verdicts.get(r.get("key"))
            if verdict:
                r["review"] = verdict
                r["status"] = verdict.get("status") or (
                    "approved" if verdict["verdict"] == "pass" else "semantic")
        return dict(seed=self.seed, status=status, reason=reason, stories=[url(a) for a in self.articles],
                    repaired=sorted(self.repaired), expanded=self.expanded, events=self.events,
                    grid=self.board, selected=self.selected, candidates=self.rows)


def run(live=False):
    lock(live)
    blind = {}
    for i, seed in enumerate(SEEDS, 1):
        name = f"build{i}"
        path = OUT / (name + ".json")
        if path.exists():
            result = load(path)
        else:
            build = Build(Client(name, live), seed)
            try:
                build.solve(replay())
            except Stop as exc:
                if exc.category == "unavailable":
                    raise
                result = build.result(exc.category, str(exc))
            else:
                result = build.result("complete", None)
            save(path, result)
        for r in result["candidates"]:
            if "key" in r:
                blind[r["key"]] = {k: r[k] for k in ("source", "answer", "direct", "indirect", "kind")}
        print(name, "locked", len(result["candidates"]), "objects", flush=True)
        usage()
    save(RUN / "blind.json", blind)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true")
    run(parser.parse_args().live)
