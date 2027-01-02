"""Offline Batch 2 checks. No development news, credentials or inference required."""
import json
from collections import Counter
from datetime import date, datetime, timezone

import pytest

import check_puzzle
from crossword import baseline, game, grid, inference, recovery, storage
from crossword.assignment import ClueAssignment, assign_clues
from crossword.contracts import Article, Candidate, Source


def story(i, title, topic, body):
    return Article(source=Source(title=title, url=f"https://example.org/story/{i}",
                                 published_date=date(2026, 12, 16)),
                   topic=topic, body=body,
                   published_at=datetime(2026, 12, 16, tzinfo=timezone.utc))


@pytest.fixture
def pool():
    entries = []
    for i, word in enumerate(("TRAILER", "WICKET", "ALBUM", "BUDGET", "MEDAL", "MERGER",
                              "ACTOR", "SINGER")):
        title = word.title() if i < 4 else f"News {i}"
        article = story(i, title, grid.TOPICS[i % 3], f"News includes {word}.")
        c = Candidate(article=article, answer=word, evidence=article.body,
                      direct=f"Straight clue {i}", indirect=f"Oblique clue {i}")
        entries.append(grid.Entry(c, "name" if i == 0 else "common"))
    return entries


def test_split_balances_all_headlines_then_topics_and_replays(pool, tmp_path, monkeypatch):
    monkeypatch.setattr(storage, "ROOT", tmp_path)
    items = {f"{i}A": e.candidate for i, e in enumerate(pool, 1)}
    articles = [e.article for e in items.values()]
    articles.append(story(99, "Medal results, actors announced", "sports", "More news."))
    assignment = assign_clues(items, articles, seed=42)
    assert assignment.entries["5A"].headline_visible  # Another source names MEDAL.
    assert not assignment.entries["7A"].headline_visible  # ACTOR is not ACTORS.
    assert Counter(c.style for c in assignment.entries.values()) == {"direct": 4, "indirect": 4}
    assert (assignment.headline_gap, assignment.topic_gap) == (1, 2)
    assert assignment == assign_clues(dict(reversed(items.items())), articles[::-1], seed=42)
    for key, clue in assignment.entries.items():
        assert clue.clue == getattr(items[key], clue.style)
    path = tmp_path / "assignment.json"
    assignment.save(path)
    assert ClueAssignment.model_validate_json(path.read_bytes()) == assignment


def test_grid_is_deterministic_and_matches_official_numbering(pool):
    layout = grid.arrange(pool, seed=42)
    assert grid.arrange(pool[::-1], seed=42) == layout
    articles = [e.candidate.article for e in pool]
    rows, words, assignment = baseline.build(pool, articles)
    assert assignment.headline_gap == 0
    assert len({w.source.url for w in words}) == 8
    plays = [game.play(words, articles, persona, 42, lambda view: "")[0]
             for persona in game.LIMITS]
    puzzle = baseline.Puzzle(puzzle_id="fixture", news_date=articles[0].source.published_date,
                             grid=rows, words=words, plays=plays)
    assert check_puzzle.check(puzzle.model_dump(mode="json")) == []


def test_skipping_the_first_complete_grid_continues_the_same_seeded_search(pool):
    first = grid.arrange(pool, seed=42)
    seen = []

    def skip_first(layout):
        seen.append(tuple(p.entry.answer for p in layout))
        return len(seen) > 1

    second = grid.arrange(pool, seed=42, max_nodes=35000, eligible=skip_first)
    assert seen == [tuple(p.entry.answer for p in layout) for layout in (first, second)]
    assert second != first
    seen.clear()
    assert grid.arrange(pool[::-1], seed=42, max_nodes=35000, eligible=skip_first) == second


def test_shared_start_gets_one_number_and_overlap_is_illegal(pool):
    across = grid.Placement(pool[4], 0, 0, False)  # MEDAL
    down = grid.Placement(pool[5], 0, 0, True)     # MERGER
    board = grid.occupied([across])
    assert grid.fits(board, down)
    assert not grid.fits(board, across)
    assert not grid.fits(board, grid.Placement(pool[2], 0, 0, True))
    assert list(grid.render([down, across])[1]) == ["1A", "1D"]


def test_grid_rejects_missing_topic_or_too_few_stories(pool):
    with pytest.raises(ValueError, match="No legal"):
        grid.arrange(pool[:-1] + [pool[0]], seed=42)
    with pytest.raises(ValueError, match="No legal"):
        grid.arrange([e for e in pool if e.candidate.article.topic != "sports"], seed=42)


@pytest.mark.parametrize("persona,limit", list(game.LIMITS.items()))
def test_misses_reveal_nothing_and_stop_on_exact_limit(pool, persona, limit):
    articles = [e.candidate.article for e in pool]
    _, words, _ = baseline.build(pool, articles)
    views = []

    def guess(view):
        views.append(view)
        return "" if len(views) == 1 else "X"

    result, trace = game.play(words, articles, persona, 42, guess)
    assert (result.gave_up, result.words_solved, len(trace)) == (True, 0, limit)
    assert [step["streak"] for step in trace] == list(range(1, limit+1))
    assert len({a.word for a in result.attempts}) == limit
    assert views[0].topic + "_fan" == persona
    assert all(set(v.pattern) == {"_"} for v in views)
    for view in views:
        assert set(view.model_dump()) == {"persona", "topic", "pattern", "clue", "news"}
        expected = {a.body for a in articles if a.topic + "_fan" == persona}
        assert {r.body for r in view.news if r.body} == expected


def test_solve_resets_streak_and_reveals_only_correct_crossings(pool):
    articles = [e.candidate.article for e in pool]
    _, words, _ = baseline.build(pool, articles)
    answers = {word.clue: word.answer for word in words}
    views = []

    def guess(view):
        views.append(view)
        return "" if len(views) == 1 else answers[view.clue]

    result, trace = game.play(words, articles, "sports_fan", 42, guess)
    assert (result.words_solved, result.gave_up) == (7, False)
    assert [t["streak"] for t in trace] == [1] + [0]*7
    assert any(v.pattern.strip("_") for v in views[2:])
    known = {}
    remaining = {w.id: w for w in words}
    for t in trace:
        patterns = {k: "".join(known.get(pos, "_") for pos in game.cells(w))
                    for k, w in remaining.items()}
        assert t["pattern"] == patterns[t["word"]]
        assert t["pattern"].count("_") / len(t["pattern"]) == min(
            p.count("_") / len(p) for p in patterns.values())
        word = remaining.pop(t["word"])
        if t["correct"]:
            known.update(zip(game.cells(word), word.answer))


def test_parse_failure_is_saved_never_scored_and_never_rerolled(tmp_path, monkeypatch):
    monkeypatch.setattr(storage, "ROOT", tmp_path)
    monkeypatch.setenv("CLOUDFLARE_ACCOUNT_ID", "0" * 32)
    monkeypatch.setenv("CLOUDFLARE_API_KEY", "dummy-only")
    monkeypatch.setenv("CLOUDFLARE_MODEL", "")
    path = tmp_path / "attempt.json"
    view = game.PlayerView(persona="sports_fan", topic="sports", clue="Prize", pattern="____", news=())
    calls = []

    def fake(*args):
        calls.append(1)
        return inference.Completion('{"guess":"I THINK GOLD"}', "stop", 80, 6, neurons=1.5)

    monkeypatch.setattr(inference, "complete", fake)
    for live in (True, True, False):
        with pytest.raises(RuntimeError, match="malformed"):
            baseline.recorded_guess(view, path, live, news_date=date(2026, 12, 16))
    record = json.loads(path.read_bytes())
    assert len(calls) == 1 and "guess" not in record
    assert record["raw_content"] == '{"guess":"I THINK GOLD"}'
    assert record["neurons"] == 1.5 and "dummy-only" not in path.read_text()
    assert game.parse_guess('{"guess":"PASS"}') == ""
    assert game.parse_guess('{"guess":"SILVER"}') == "SILVER"


def test_repair_once_then_expand_same_day_with_the_same_reviewer(pool, tmp_path, monkeypatch):
    monkeypatch.setattr(storage, "ROOT", tmp_path)
    first, second = [e.candidate.article for e in pool[:2]]
    reviewed, requests, days = [], [], []

    def review(article, record, stage):
        reviewed.append((article, stage))
        return ([pool[1]] if article == second else []), {
            "pairs": [{"review": "unsupported detail"}], "contract_rejections": []}

    def repair(role, prompts, *args, **kwargs):
        requests.append(prompts)
        assert first.body in prompts[1]["content"] and "unsupported detail" in prompts[1]["content"]
        return {}

    def expand(day):
        days.append(day)
        return [first, second]

    monkeypatch.setattr(recovery, "observe", repair)
    selected, pack = recovery.recover_pool([first], lambda a: {}, review, expand, bool, tmp_path)
    assert selected == [pool[1]] and pack == [first, second]
    assert days == [first.source.published_date] and len(requests) == 1
    assert reviewed == [(first, "original"), (first, "repair"), (second, "original")]
