"""Protection of the historical result and the seven-call qualification ceiling."""
from types import SimpleNamespace

import pytest

from crossword import budget, fresh_jan2 as fresh, jan2, storage


def test_original_failed_history_is_read_only_after_the_rule_change(tmp_path, monkeypatch):
    monkeypatch.setattr(jan2, "OUT", tmp_path)
    path = tmp_path / "history.json"
    original = b'{"passed":false,"counts":{"false_accept":1}}'
    path.write_bytes(original)
    monkeypatch.setattr(jan2, "missing_groups", lambda:pytest.fail("Attempted new inference"))
    assert jan2.history(live=True) is False
    assert path.read_bytes() == original


def test_no_eighth_fresh_request_even_when_the_provider_has_refilled(monkeypatch):
    monkeypatch.setattr(fresh, "datetime", SimpleNamespace(now=lambda tz:jan2.datetime(2027,1,2)))
    monkeypatch.setattr(fresh, "ledger", lambda folder:[dict(total_tokens=10)]*7)
    monkeypatch.setattr(budget.Client, "ask", lambda *a:pytest.fail("Unexpected paid request"))
    with pytest.raises(budget.Stop, match="seven-call"):
        fresh.Client("joint", True).ask("review", ([],{}))


def test_review_keeps_full_sources_and_excludes_only_definitive_local_failures(tmp_path, monkeypatch):
    from test_training_build import synthetic_articles
    monkeypatch.setattr(storage, "ROOT", tmp_path)
    monkeypatch.setattr(fresh, "RUN", tmp_path)
    plans = []
    for i in (1,2):
        articles = synthetic_articles(jan2.DEV_DAY)
        data, options = jan2.select_layout(articles, 42, set())
        rows = fresh.deepcopy(data["rows"])
        for k,row in rows.items():
            row["variants"] = dict(direct=dict(status="pending", text="Winner in the final"),
                                   indirect=dict(status="pending", text="Opening in Bristol on May 12"))
        storage.save(tmp_path/f"generated{i}.json", dict(rows=rows,lock=storage.fingerprint(data)))
        plans.append((data,options,articles))
    builds,batches = fresh.prepare_review(plans)
    items = [item for batch in batches for item in batch]
    assert len(batches) == 3
    assert len({t[0] for t in items}) == 16
    assert all(t[0].endswith("i") for t in items)
    for batch in batches:
        prompt, _ = fresh.review_request(batch)
        assert all(article.body in prompt[1]["content"] for _,article,_,_ in batch)
    for rows in builds:
        assert all(r["variants"]["direct"]["status"] == "reject" for r in rows.values())
        assert all(r["variants"]["indirect"]["status"] == "pending" for r in rows.values())
