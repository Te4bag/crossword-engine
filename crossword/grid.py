"""Connected 9×9 grids. Translate partial layouts to avoid searching blank margins."""
import random
from collections import Counter
from dataclasses import dataclass

from .contracts import Candidate

SIZE = 9
COUNT = 8
TOPICS = ("sports", "entertainment", "current_affairs")


@dataclass(frozen=True)
class Entry:
    candidate: Candidate
    kind: str

    @property
    def answer(self):
        return self.candidate.answer

    @property
    def story(self):
        return str(self.candidate.article.source.url)


@dataclass(frozen=True)
class Placement:
    entry: Entry
    row: int
    col: int
    down: bool

    def at(self, i):
        return (self.row + i * self.down, self.col + i * (not self.down))


def occupied(layout):
    board = {}
    for p in layout:
        for i, letter in enumerate(p.entry.answer):
            board[p.at(i)] = letter
    return board


def fits(board, p):
    """Require a real crossing and forbid extensions, side contacts and overlaps."""
    if p.at(-1) in board or p.at(len(p.entry.answer)) in board:
        return False
    crossed = False
    for i, letter in enumerate(p.entry.answer):
        r, c = p.at(i)
        if (r, c) in board:
            if board[r, c] != letter or p.at(i-1) in board or p.at(i+1) in board:
                return False
            crossed = True
        elif any((r + k * (not p.down), c + k * p.down) in board for k in (-1, 1)):
            return False
    return crossed


def extensions(board, entry):
    if not board:
        yield Placement(entry, 0, 0, False)
        return
    for (r, c), letter in board.items():
        for i, ch in enumerate(entry.answer):
            if ch != letter:
                continue
            for down in (False, True):
                p = Placement(entry, r - i * down, c - i * (not down), down)
                if fits(board, p):
                    yield p


def bounds(layout):
    rows, cols = zip(*(p.at(i) for p in layout for i in (0, len(p.entry.answer)-1)))
    return min(rows), min(cols), max(rows)-min(rows)+1, max(cols)-min(cols)+1


class SearchLimit(RuntimeError):
    """Reaching a computational limit is not evidence that a grid is impossible."""


def arrange(entries, seed, *, max_nodes=None, distinct_facts=None, eligible=None,
            require_mix=True, preference=None, compatible=None):
    """Return the first legal solution in deterministic seeded candidate order."""
    ordered = sorted(entries, key=lambda e: (e.story, e.answer))
    random.Random(seed).shuffle(ordered)
    if preference is not None:
        ordered.sort(key=preference)  # stable, with seeded ties
    visited = set()

    def search(layout, available):
        left = COUNT - len(layout)
        counts = Counter(p.entry.candidate.article.topic for p in layout)
        need = {t: max(0, 2-counts[t]) for t in TOPICS} if require_mix else {}
        if sum(need.values()) > left:
            return None
        if not left:
            if ((not require_mix or {p.entry.kind for p in layout} == {"name", "common"})
                    and (eligible is None or eligible(layout))):
                return layout
            return None
        used = [p.entry.story for p in layout]
        can_repeat = distinct_facts is not None and len(set(used)) == len(used)
        if len({e.story for e in available}) + int(can_repeat) < left:
            return None
        if any(
            len({e.story for e in available if e.candidate.article.topic == t}) + int(can_repeat) < minimum
            for t, minimum in need.items() if minimum
        ):
            return None
        if require_mix and not {"name", "common"}.issubset(
                {e.kind for e in available} | {p.entry.kind for p in layout}):
            return None
        board = occupied(layout)
        for entry in available:
            if sum(need.values()) == left and not need.get(entry.candidate.article.topic):
                continue
            if entry.story in used:
                if not can_repeat:
                    continue
                other = next(p.entry for p in layout if p.entry.story == entry.story)
                if not distinct_facts(entry, other):
                    continue
            if compatible is not None and not compatible(layout, entry):
                continue
            for p in extensions(board, entry):
                added = layout + (p,)
                top, side, height, width = bounds(added)
                if max(height, width) > SIZE:
                    continue
                key = tuple(sorted((q.entry.story, q.entry.answer, q.row-top, q.col-side, q.down)
                                   for q in added))
                if key in visited:
                    continue
                if max_nodes is not None and len(visited) >= max_nodes:
                    raise SearchLimit("Grid search exhausted its node budget")
                visited.add(key)
                remaining = [e for e in available if (can_repeat or e.story != entry.story)
                             and e.answer != entry.answer]
                result = search(added, remaining)
                if result:
                    return result
        return None

    result = search((), ordered)
    if not result:
        raise ValueError("No legal eight-story grid satisfying topic and word mix constraints")
    top, side, height, width = bounds(result)
    return tuple(Placement(p.entry, p.row-top+(SIZE-height)//2, p.col-side+(SIZE-width)//2, p.down)
                 for p in result)


def render(layout):
    board = occupied(layout)
    grid = tuple("".join(board.get((r, c), "#") for c in range(SIZE)) for r in range(SIZE))
    ordered = sorted(layout, key=lambda p: (p.row, p.col, p.down))
    starts = {}
    numbered = {}
    for p in ordered:
        n = starts.setdefault((p.row, p.col), len(starts)+1)
        numbered[f"{n}{'D' if p.down else 'A'}"] = p
    return grid, numbered
