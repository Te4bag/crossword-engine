"""Contracts for the daily corpus, private puzzle and the player's restricted view."""
from datetime import date, datetime, timedelta, timezone
from typing import Annotated, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, model_validator

IST = timezone(timedelta(hours=5, minutes=30))
Topic = Literal["sports", "entertainment", "current_affairs", "other"]
Persona = Literal["sports_fan", "entertainment_fan", "current_affairs_fan"]
Condition = Literal["no_news", "headlines", "permitted"]
Style = Literal["direct", "indirect"]
Answer = Annotated[str, Field(pattern=r"^[A-Z]{3,9}$")]
Text = Annotated[str, Field(min_length=1)]
WordId = Annotated[str, Field(pattern=r"^[1-8][AD]$")]


class Record(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, str_strip_whitespace=True)


class Source(Record):
    title: Text
    url: HttpUrl
    published_date: date


class Article(Record):
    source: Source
    published_at: datetime
    topic: Topic
    body: Text

    @model_validator(mode="after")
    def verify_publication(self) -> Self:
        if self.published_at.utcoffset() is None:
            raise ValueError("Publication timestamp needs a timezone")
        if self.published_at.astimezone(IST).date() != self.source.published_date:
            raise ValueError("Publication date disagrees with IST timestamp")
        return self


class Candidate(Record):
    article: Article
    answer: Answer
    evidence: Text
    direct: Text
    indirect: Text

    @model_validator(mode="after")
    def check_grounding(self) -> Self:
        import re

        if self.evidence not in self.article.body:
            raise ValueError("Evidence must be a verbatim article passage")
        if not re.search(rf"\b{self.answer}\b", self.evidence, re.I):
            raise ValueError("Pilot answer missing from evidence")
        if self.direct.casefold() == self.indirect.casefold():
            raise ValueError("Clue variants are identical")
        for clue in (self.direct, self.indirect):
            if self.answer in re.sub("[^A-Z]", "", clue.upper()):
                raise ValueError("Clue contains the answer")
        return self


class Reading(Record):
    headline: Text
    body: Text | None = None


class PlayerView(Record):
    persona: Persona
    topic: Topic
    clue: Text
    pattern: Annotated[str, Field(pattern=r"^[A-Z_]{3,9}$")]
    news: tuple[Reading, ...]


def reading_pack(articles: tuple[Article, ...], persona: Persona,
                 condition: Condition) -> tuple[Reading, ...]:
    if condition == "no_news":
        return ()
    return tuple(
        Reading(headline=a.source.title,
                body=a.body if condition == "permitted" and persona == a.topic + "_fan" else None)
        for a in articles
    )


class Word(Record):
    id: WordId
    direction: Literal["across", "down"]
    row: int = Field(ge=1, le=9)
    col: int = Field(ge=1, le=9)
    answer: Answer
    clue: Text
    topic: Topic
    source: Source


class Attempt(Record):
    word: WordId
    guess: str


class Play(Record):
    persona: Persona
    attempts: tuple[Attempt, ...]
    gave_up: bool
    words_solved: int = Field(ge=0, le=8)


class Puzzle(Record):
    puzzle_id: Text
    news_date: date
    grid: tuple[Annotated[str, Field(pattern=r"^[A-Z#]{9}$")], ...] = Field(min_length=9, max_length=9)
    words: tuple[Word, ...] = Field(min_length=8, max_length=8)
    plays: tuple[Play, ...] = Field(min_length=3, max_length=3)

    @model_validator(mode="after")
    def verify_sources(self) -> Self:
        if any(w.source.published_date != self.news_date for w in self.words):
            raise ValueError("Source date differs from news date")
        return self


class Trial(Record):
    model: Text
    item: int
    style: Style
    condition: Condition
    guess: str | None  # None means no usable response, "" means an explicit pass.
    correct: bool | None
    seconds: float = Field(ge=0)
    prompt_tokens: int | None = None
    completion_tokens: int | None = None
    error: str | None = None
