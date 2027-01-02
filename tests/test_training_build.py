"""Synthetic news and structured creator responses. No credentials or downloads."""
import json
from datetime import date, datetime, timezone
from types import SimpleNamespace

import pytest

from crossword import grid, news, storage, training_build as tb
from crossword.contracts import Article, Source


DAY = date(2001, 1, 1)


def synthetic_articles(day):
    articles = []
    for i, word in enumerate(("Trailer", "wicket", "album", "budget", "medal",
                              "merger", "actor", "singer")):
        source = Source(title=f"{word} opened", published_date=day,
                        url=f"https://example.org/{day}/{i}")
        articles.append(Article(source=source, topic=grid.TOPICS[i % 3],
            published_at=datetime(day.year, day.month, day.day, tzinfo=timezone.utc),
            body=f"In Bristol the {word} opened {i+2} venues in Wales on May 12 to record crowds."))
    return articles


class SyntheticCreator:
    def __init__(self):
        self.calls = []

    def ask(self, kind, request):
        self.calls.append(kind)
        fields = request[1]["json_schema"]["schema"]["properties"]
        if kind == "review":
            return {k:dict(support="grounded", rival="NONE", unique=True,
                           exclusion="Wales opening") for k in fields}
        tasks = json.loads(request[0][1]["content"])
        replies = {}
        for k, obj in fields.items():
            number = tasks[k]["evidence"][0].split(" opened ")[1].split()[0]
            styles = dict(direct=f"Bristol opening of {number} venues on May 12",
                          indirect=f"Record crowds in Wales at {number} venues")
            replies[k] = {s:styles[s] for s in obj["properties"]}
        return replies


def install_synthetic_creator(monkeypatch, days):
    api = SyntheticCreator()
    monkeypatch.setattr(tb, "TRAINING_DAYS", tuple(days))
    monkeypatch.setattr(tb, "_collect", lambda day, directory, offset, live:
                        synthetic_articles(day) if not offset else [])
    monkeypatch.setattr(tb, "_client", lambda day, directory, live:api)
    return api


def test_eight_distinct_sources_generate_and_replay_the_same_selection(tmp_path, monkeypatch):
    monkeypatch.setattr(storage, "ROOT", tmp_path)
    install_synthetic_creator(monkeypatch, [DAY])
    result = tb.build(DAY, tmp_path, seed=42)
    assert len({w.source.url for w in result["words"]}) == 8
    assert result["diagnostics"]["assignments"] == 256
    assert result == tb.build(DAY, tmp_path, seed=42)
    with pytest.raises(ValueError, match="Changed creator checkpoint"):
        tb.build(DAY, tmp_path, seed=43)


def test_no_wrong_day_or_offline_network_use(tmp_path, monkeypatch):
    monkeypatch.setattr(storage, "ROOT", tmp_path)
    monkeypatch.setattr(news.AllIndia, "fetch", lambda *args:pytest.fail("Unexpected network access"))
    with pytest.raises(ValueError, match="Outside"):
        tb.build(DAY, tmp_path, seed=42)
    with pytest.raises(ValueError, match="training date"):
        news.AllIndia().collect_training(news.DEV_DAY, tmp_path)
    monkeypatch.setattr(tb, "TRAINING_DAYS", (DAY,))
    with pytest.raises(tb.budget.Stop, match="Missing offline"):
        tb.build(DAY, tmp_path, seed=42)


def test_cannot_use_a_later_dates_reserved_request(tmp_path, monkeypatch):
    days = tuple(date(2001, 1, d) for d in range(1, 6))
    monkeypatch.setattr(tb, "TRAINING_DAYS", days)
    api = tb._client(days[0], tmp_path, live=False)
    assert api.protected == (64, 128000)
    prior = [dict(phase="history", total_tokens=2000, limits=dict(requests_left=64))]
    with pytest.raises(tb.budget.Stop, match="protected allocation"):
        tb.budget.check(prior, api.phase, 3200, api.limits, protected=api.protected)
    assert tb._reserve(days[-1]) == (0, 0)


def test_interrupted_creator_request_remains_reserved_and_is_not_retried(tmp_path, monkeypatch):
    monkeypatch.setattr(storage, "ROOT", tmp_path)
    monkeypatch.setattr(tb, "TRAINING_DAYS", (DAY,))
    monkeypatch.setattr(tb, "_qualification", lambda:[])
    monkeypatch.setattr(storage.Settings, "load", lambda *args, **kwargs:
                        SimpleNamespace(model=tb.development.CREATOR))
    calls = []

    def interrupt(*args, **kwargs):
        calls.append(1)
        raise KeyboardInterrupt

    monkeypatch.setattr(tb.budget.inference, "complete", interrupt)
    option = tb.local_pool.shortlist(synthetic_articles(DAY))[0]
    request = tb.repair41.make_prompt({"1A":(option, tb.STYLES, None)})
    api = tb._client(DAY, tmp_path, live=True)
    with pytest.raises(KeyboardInterrupt):
        api.ask("generate", request)
    record, = tb.budget.ledger(tmp_path)
    assert record["error"] == "pending"
    assert tb.budget.charge(record) == record["reserve"] > 0
    with pytest.raises(RuntimeError, match="Unresolved creator request"):
        api.ask("generate", request)
    assert calls == [1]


@pytest.mark.parametrize("malformed", ["generate", "review"])
def test_malformed_creator_response_halts_before_the_next_call(tmp_path, monkeypatch, malformed):
    monkeypatch.setattr(storage, "ROOT", tmp_path)
    monkeypatch.setattr(tb, "TRAINING_DAYS", (DAY,))
    monkeypatch.setattr(tb, "_collect", lambda *args:synthetic_articles(DAY))
    fake = SyntheticCreator()

    def bad_response(self, kind, request):
        data = fake.ask(kind, request)
        if kind == malformed:
            row = next(iter(data.values()))
            if kind == "review":
                row["rival"] = ""
            else:
                row["direct"] = None
        return data

    monkeypatch.setattr(tb.budget.Client, "ask", bad_response)
    with pytest.raises(ValueError, match="Malformed"):
        tb.build(DAY, tmp_path, seed=42)
    assert fake.calls == (["generate"] if malformed == "generate" else ["generate", "generate", "review"])


def test_single_repair_round_caps_three_stories_and_keeps_sound_siblings(tmp_path, monkeypatch):
    monkeypatch.setattr(storage, "ROOT", tmp_path)
    api = install_synthetic_creator(monkeypatch, [DAY])
    original = api.ask

    def reject_direct(kind, request):
        data = original(kind, request)
        if kind == "generate":
            for row in data.values():
                row["direct"] = ""
        return data

    monkeypatch.setattr(api, "ask", reject_direct)
    result = tb.build(DAY, tmp_path, seed=42)
    assert api.calls.count("repair") == 1
    assert len(result["diagnostics"]["repairs"]) == 3
    assert result["diagnostics"]["adjustable"] == 3
    assert all("indirect" in v for v in result["variants"].values())


def test_recovery_reuses_seven_good_entries_and_generates_only_one_replacement(tmp_path, monkeypatch):
    monkeypatch.setattr(storage, "ROOT", tmp_path)
    api = install_synthetic_creator(monkeypatch, [DAY])
    articles = synthetic_articles(DAY)
    old = articles[1]
    articles[1] = old.model_copy(update={"source":old.source.model_copy(update={"title":"wicket"})})
    replacement = old.model_copy(update={
        "source":Source(title="ticket opened", url="https://example.org/new", published_date=DAY),
        "body":old.body.replace("wicket", "ticket").replace("3 venues", "13 venues")})
    offsets, generated = [], []

    def collect(day, directory, offset, live):
        offsets.append(offset)
        return [replacement] if offset else articles

    original = api.ask

    def no_wicket_clues(kind, request):
        data = original(kind, request)
        if kind != "review":
            for k, task in json.loads(request[0][1]["content"]).items():
                generated.append(task["answer"])
                if task["answer"] == "WICKET":
                    data[k] = dict(direct="", indirect="")
        return data

    monkeypatch.setattr(tb, "_collect", collect)
    monkeypatch.setattr(api, "ask", no_wicket_clues)
    result = tb.build(DAY, tmp_path, seed=42)
    assert offsets == [0, 7]
    assert generated[8:] == ["WICKET", "TICKET"]
    assert result["diagnostics"]["layouts"] == 2
    assert "TICKET" in {w.answer for w in result["words"]}
    assert result["diagnostics"]["assignments"] == 256


def test_prefer_more_adjustable_reviewed_entries_without_an_extra_request(monkeypatch):
    corpus = synthetic_articles(DAY)
    corpus.append(corpus[1].model_copy(update={
        "source":Source(title="ticket opened", url="https://example.org/new", published_date=DAY),
        "body":corpus[1].body.replace("wicket", "ticket").replace("3 venues", "13 venues")}))
    pool = tb.local_pool.shortlist(corpus)
    first = grid.arrange([o for o in pool if o.answer != "TICKET"], seed=42)
    second = grid.arrange([o for o in pool if o.answer != "WICKET"], seed=42)
    reviewed = {}
    for layout in (first, second):
        _, options, rows = tb._prepare(layout, {})
        result = tb.safeguards.build(options, rows, corpus, SyntheticCreator())
        reviewed.update({tb._key(o):result["rows"][k] for k,o in options.items()})
    wicket = next(r for r in reviewed.values() if r["answer"] == "WICKET")
    wicket["variants"]["direct"] = dict(status="abstain", text="")

    def two_complete_layouts(entries, seed, *, max_nodes, eligible):
        assert not eligible(first)
        assert eligible(second)
        return second

    monkeypatch.setattr(grid, "arrange", two_complete_layouts)
    assert tb._best_reviewed(pool, corpus, reviewed, seed=42) == second
