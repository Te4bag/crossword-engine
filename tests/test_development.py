"""Offline B1c.6 checks for grounding, provider accounting and first observations."""
import json
from datetime import date, datetime, timezone

import pytest

from crossword import development, inference, storage
from crossword.contracts import Article, Source


def test_candidate_evidence_comes_from_the_cited_passage():
    article = Article(
        source=Source(title="Final results", url="https://example.org/sports",
                      published_date=date(2026, 12, 16)),
        topic="sports", published_at=datetime(2026, 12, 16, tzinfo=timezone.utc),
        body="### Final\n\nIndia won gold in the relay.\n\nJapan came second.",
    )
    entry = dict(answer="GOLD", passage=1, direct="India's relay prize",
                 indirect="Medal won by the fastest relay team")
    data = {"candidates": [entry, entry, dict(entry, passage=2),
                           dict(entry, passage=3), dict(entry, direct="G-O-L-D medal")]}
    result = development.candidates(article, json.dumps(data))
    assert result["accepted"] == [dict(answer="GOLD", evidence="India won gold in the relay.",
                                        direct=entry["direct"], indirect=entry["indirect"])]
    assert len(result["rejected"]) == 4
    quoted = dict(answer="GOLD", evidence="India won gold in the relay.",
                  direct=entry["direct"], indirect=entry["indirect"])
    data = {"candidates": [quoted, dict(quoted, evidence="India won gold yesterday.")]}
    result = development.candidates(article, json.dumps(data), numbered=False)
    assert result["accepted"] == [quoted]
    assert len(result["rejected"]) == 1 and "verbatim" in result["rejected"][0]


@pytest.mark.parametrize("usage_fields, headers, expected", [
    ({"neurons": 2.75}, {"cf-ai-neurons": "3"}, 2.75),
    ({}, {"cf-ai-neurons": "3.5"}, 3.5),
    ({}, {}, None),
    ({}, {"cf-ai-neurons": "NaN"}, None),
])
def test_reported_neurons_are_separate_from_token_estimates(usage_fields, headers, expected):
    usage = dict(prompt_tokens=100, completion_tokens=10, total_tokens=110,
                 completion_tokens_details={"reasoning_tokens": 8}, **usage_fields)
    message = {"content": "GOLD", "reasoning_content": "private thought"}
    data = {"usage": usage, "choices": [{"message": message, "finish_reason": "stop"}]}
    reply = inference.completion_from_response(data, headers, {})
    assert reply.neurons == expected
    assert reply.total_tokens == 110 and reply.reasoning_tokens == 8
    assert reply.reasoning_present and "private thought" not in repr(reply)
    estimate = development.estimated_neurons(dict(model=development.PLAYER, **usage))
    assert estimate == pytest.approx(1.18183)


def test_player_requests_thinking_off_and_preserves_failed_usage(tmp_path, monkeypatch):
    monkeypatch.setattr(storage, "ROOT", tmp_path)
    monkeypatch.setenv("CLOUDFLARE_ACCOUNT_ID", "0" * 32)
    monkeypatch.setenv("CLOUDFLARE_API_KEY", "dummy-only")
    monkeypatch.setenv("CLOUDFLARE_MODEL", "")
    calls = []

    def fake(settings, model, messages, options):
        assert model == development.PLAYER
        assert settings.base_url.startswith("https://api.cloudflare.com/")
        assert options == {"chat_template_kwargs": {"enable_thinking": False}}
        calls.append(model)
        return inference.Completion("Not a word", "stop", 100, 12, neurons=1.23)

    monkeypatch.setattr(inference, "complete", fake)
    path = tmp_path / "trial.json"
    result = development.observe("player", [], path, live=True)
    assert result["error"] == "ValueError" and "guess" not in result
    assert result["neurons"] == 1.23 and result["completion_tokens"] == 12
    assert development.observe("player", [], path, live=True) == result
    assert len(calls) == 1
    assert "dummy-only" not in path.read_text() and "Not a word" not in path.read_text()
    with pytest.raises(ValueError, match="differs"):
        development.observe("player", [{"role": "user", "content": "changed"}], path, live=True)
