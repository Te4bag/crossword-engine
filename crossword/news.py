"""Date-scoped retrieval of original AllIndia.news work, excluding syndicated feeds."""
import argparse
import json
import re
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Protocol
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from urllib.robotparser import RobotFileParser

from .contracts import IST, Article, Source, Topic
from .storage import CACHE, RUNS, event, fingerprint, save

DEV_DAY = date(2026, 12, 16)
TRAINING_DAYS = tuple(date(2026, 12, d) for d in range(21, 26))
ORIGIN = "https://allindia.news"
LICENSE = "https://creativecommons.org/licenses/by/4.0/"
AGENT = "CrosswordResearch/0.1"
SECTIONS = {"sports": "sports", "entertainment": "entertainment", "india": "current_affairs"}
INDEX = CACHE / "allindia" / f"{DEV_DAY}.json"
LOG = RUNS / "news.jsonl"


class Provider(Protocol):
    def collect(self, day: date) -> list[Article]: ...


def parse_story(text: str, link: str, day: date, topic: Topic) -> Article:
    """Use publisher front matter and the complete regular edition, excluding alternate editions."""
    if not re.fullmatch(r"https://allindia\.news/news/[a-z0-9-]+/", link):
        raise ValueError("non-original URL")
    parts = text.replace("\r\n", "\n").split("---\n", 2)
    if len(parts) != 3 or parts[0].strip():
        raise ValueError("missing front matter")
    _, header, story = parts
    meta = dict(re.findall(r'^(\w+): "([^"\n]+)"$', header, re.M))
    if (meta.get("canonical") != link or meta.get("language") != "en-IN"
            or meta.get("site") != "AllIndia.news"):
        raise ValueError("publisher, language or canonical mismatch")
    for field in ("published", "updated"):
        try:
            stamp = datetime.fromisoformat(meta[field])
        except (KeyError, ValueError) as exc:
            raise ValueError("missing timestamp") from exc
        if stamp.utcoffset() is None or stamp.astimezone(IST).date() != day:
            raise ValueError(f"off-day {field}")
    title = re.search(r"^# (.+)$", story, re.M)
    regular = re.search(r"^## Regular mode\n(.*?)(?=^## (?:Student mode|Sources)\s*$)", story, re.M | re.S)
    if not title or not regular or "\n## Sources\n" not in story:
        raise ValueError("incomplete edition")
    body = re.sub(r" *\[\d+\]", "", regular[1]).strip()
    if not body or body.endswith(("…", "...")):
        raise ValueError("truncated body")
    return Article(source=Source(title=title[1], url=link, published_date=day),
                   published_at=meta["published"], topic=topic, body=body)


def distinct(items: list[Article]) -> list[Article]:
    """Remove exact duplicates. Inspect event-level overlap before the pilot."""
    seen = set()
    result = []
    for a in items:
        keys = {str(a.source.url), a.source.title.casefold(), " ".join(a.body.lower().split())}
        if not keys.intersection(seen):
            result.append(a)
            seen.update(keys)
    return result


def snapshot(items: list[Article]) -> dict:
    data = [a.model_dump(mode="json") for a in items]
    return {"articles": data, "sha256": fingerprint(data), "fetched": datetime.now(timezone.utc).isoformat(),
            "publisher": "AllIndia.news", "license": LICENSE,
            "changes": "Regular edition text only. Inline numeric reference markers removed."}


def replay(path: Path = INDEX, day: date = DEV_DAY) -> list[Article]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if fingerprint(data["articles"]) != data["sha256"]:
        raise ValueError("Snapshot checksum mismatch")
    items = [Article.model_validate(a) for a in data["articles"]]
    if any(a.source.published_date != day for a in items):
        raise ValueError("Wrong news day in snapshot")
    return items


class AllIndia:
    def __init__(self):
        self.robots = RobotFileParser()

    def fetch(self, path: str) -> str:
        url = ORIGIN + path
        if path != "/robots.txt" and not self.robots.can_fetch(AGENT, url):
            raise ValueError("Disallowed by robots.txt")
        request = Request(url, headers={"User-Agent": AGENT})
        with urlopen(request, timeout=20) as response:
            if response.url != url:
                raise ValueError("Unexpected redirect")
            return response.read().decode("utf-8")

    def story(self, task: tuple[str, Topic, date]):
        path, topic, day = task
        try:
            text = self.fetch(path + "index.md")
            return parse_story(text, ORIGIN + path, day, topic), ""
        except HTTPError as exc:
            return None, f"HTTP {exc.code}"
        except (OSError, ValueError) as exc:
            return None, str(exc)[:80]

    def collect(self, day: date, *, offset: int = 0) -> list[Article]:
        if day != DEV_DAY:
            raise ValueError("Only the development day is enabled")
        return self._collect(day, offset, CACHE / "allindia", LOG)

    def collect_training(self, day: date, directory: Path, *, offset: int = 0) -> list[Article]:
        if day not in TRAINING_DAYS or offset not in (0, 7):
            raise ValueError("Expected a training date and a permitted archive slice")
        return self._collect(day, offset, directory, directory / "news.jsonl")

    def _collect(self, day, offset, directory, log):
        self.robots.parse(self.fetch("/robots.txt").splitlines())
        policy = self.fetch("/LICENSE.txt")
        if "https://allindia.news/news/" not in policy or LICENSE not in policy:
            raise ValueError("Publisher licence changed. Review original-story permissions.")
        save(directory / f"license-{fingerprint(policy)[:12]}.json",
             {"url": ORIGIN + "/LICENSE.txt", "text": policy})
        tasks = []
        for section, topic in SECTIONS.items():
            html = self.fetch(f"/{day:%Y/%m/%d}/{section}/")
            paths = list(dict.fromkeys(re.findall(r'href="(/news/[a-z0-9-]+/)"', html)))
            event(log, "archive", day=day.isoformat(), offset=offset, section=section, discovered=len(paths))
            tasks.extend((p, topic, day) for p in paths[offset:offset+7])
        items = []
        with ThreadPoolExecutor(max_workers=2) as pool:
            for (path, topic, _), (item, reason) in zip(tasks, pool.map(self.story, tasks)):
                event(log, "story", story_path=path, topic=topic, accepted=bool(item), reason=reason)
                if item:
                    items.append(item)
                else:
                    print("EXCLUDED", path, reason)
        result = distinct(items)
        event(log, "coverage", fetched=len(tasks), valid=len(items), unique=len(result))
        return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true", help="Fetch only when there is no existing snapshot")
    args = parser.parse_args()
    start = time.monotonic()
    if not INDEX.exists() and args.live:
        items = AllIndia().collect(DEV_DAY)
        if items:
            save(INDEX, snapshot(items))
    if not INDEX.exists():
        raise SystemExit("No cache. Use --live to retrieve the development day.")
    items = replay()
    for i, a in enumerate(items):
        print(i, a.topic, len(a.body.split()), a.source.title)
    counts = Counter(a.topic for a in items)
    print("Articles", dict(counts), "seconds", round(time.monotonic() - start, 3))
    if not all(counts[t] >= 2 for t in SECTIONS.values()):
        raise SystemExit("FAIL expected at least two articles per topic")


if __name__ == "__main__":
    main()
