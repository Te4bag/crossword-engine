"""Assign clue styles after the eight entries and their grid positions are fixed."""
import random
import re
from collections import Counter
from collections.abc import Mapping, Sequence
from itertools import combinations
from pathlib import Path

from .contracts import Answer, Article, Candidate, Record, Style, Text, Topic, WordId
from .storage import save


class AssignedClue(Record):
    answer: Answer
    topic: Topic
    headline_visible: bool
    style: Style
    clue: Text


class ClueAssignment(Record):
    """Private creator record. Only the selected wording goes into the puzzle clue."""

    seed: int
    headline_gap: int
    topic_gap: int
    tied_splits: int
    entries: dict[WordId, AssignedClue]

    def save(self, path: Path) -> None:
        save(path, self.model_dump(mode="json"))


def assign_clues(entries: Mapping[str, Candidate], articles: Sequence[Article], *,
                 seed: int) -> ClueAssignment:
    """Compare all 70 splits. Use the seed only to break ties between best splits."""
    if len(entries) != 8 or len({c.answer for c in entries.values()}) != 8:
        raise ValueError("Expected eight distinct answers on a fixed grid")
    ids = sorted(entries)
    # All personas see all headlines, including those of unselected stories.
    titles = [article.source.title for article in articles]
    if not {c.article for c in entries.values()}.issubset(articles):
        raise ValueError("Every selected story must be in the reading pack")
    visible = {
        key for key in ids
        if any(re.search(rf"\b{entries[key].answer}\b", title, re.I) for title in titles)
    }
    topics = {key: entries[key].article.topic for key in ids}
    totals = Counter(topics.values())

    def imbalance(direct):
        # With equal group sizes, balancing visible answers also balances hidden ones.
        headline_gap = abs(2 * len(visible.intersection(direct)) - len(visible))
        counts = Counter(topics[key] for key in direct)
        topic_gap = sum(abs(2 * counts[t] - total) for t, total in totals.items())
        return headline_gap, topic_gap

    scores = {split: imbalance(split) for split in combinations(ids, 4)}
    best = min(scores.values())
    tied = [split for split, score in scores.items() if score == best]
    direct = random.Random(seed).choice(tied)
    selected = {}
    for key in ids:
        candidate = entries[key]
        style = "direct" if key in direct else "indirect"
        selected[key] = AssignedClue(
            answer=candidate.answer, topic=topics[key], headline_visible=key in visible,
            style=style, clue=getattr(candidate, style),
        )
    return ClueAssignment(seed=seed, headline_gap=best[0], topic_gap=best[1],
                          tied_splits=len(tied), entries=selected)
