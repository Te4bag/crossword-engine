import hashlib
import json
from datetime import date, datetime, timezone

import pytest
from pydantic import ValidationError

import check_puzzle
from crossword.contracts import Article, Candidate, PlayerView, Puzzle, Source, reading_pack
from crossword.storage import ROOT, VALIDATOR_SHA256, fingerprint, local


def test_validator_is_original():
    actual = hashlib.sha256((ROOT / "check_puzzle.py").read_bytes()).hexdigest()
    assert actual == VALIDATOR_SHA256


def test_sample_round_trips_through_official_checker():
    expected = json.loads((ROOT / "sample_puzzle.json").read_text(encoding="utf-8"))
    actual = Puzzle.model_validate(expected).model_dump(mode="json")
    assert actual == expected
    assert check_puzzle.check(actual) == []


def article(topic):
    source = Source(title=f"{topic} headline", url="https://example.org/story",
                    published_date=date(2026, 12, 16))
    return Article(source=source, topic=topic, body=f"{topic} team wins gold.",
                   published_at=datetime(2026, 12, 15, 18, 30, tzinfo=timezone.utc))


def test_utc_day_boundary_uses_ist():
    data = article("sports").model_dump()
    data["published_at"] = "2026-12-15T18:29:59Z"
    with pytest.raises(ValidationError, match="IST"):
        Article(**data)


@pytest.mark.parametrize("condition, expected", [
    ("no_news", []),
    ("headlines", [None, None, None]),
    ("permitted", ["sports team wins gold.", None, None]),
])
def test_player_sees_only_permitted_news(condition, expected):
    corpus = tuple(article(t) for t in ("sports", "entertainment", "current_affairs"))
    pack = reading_pack(corpus, "sports_fan", condition)
    assert [entry.body for entry in pack] == expected
    view = PlayerView(persona="sports_fan", topic="sports", clue="Prize", pattern="____", news=pack)
    assert set(view.model_dump()) == {"persona", "topic", "clue", "pattern", "news"}
    assert "example.org" not in view.model_dump_json()
    with pytest.raises(ValidationError, match="Extra inputs"):
        PlayerView(**view.model_dump(), answer="GOLD")


def test_reject_unsupported_evidence_and_punctuated_leak():
    data = dict(article=article("sports"), answer="GOLD", evidence="team wins gold",
                direct="Top prize", indirect="Best podium finish")
    Candidate(**data)
    with pytest.raises(ValidationError, match="verbatim"):
        Candidate(**{**data, "evidence": "made up gold"})
    with pytest.raises(ValidationError, match="contains"):
        Candidate(**{**data, "direct": "G-O-L-D?"})


def test_cache_identity_and_write_boundary():
    assert fingerprint({"b": 1, "a": 2}) == fingerprint({"a": 2, "b": 1})
    with pytest.raises(ValueError, match="inside the project"):
        local(ROOT.parent / "outside.json")
