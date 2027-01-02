"""Local answer and evidence extraction, independent of guesses and historical reviews."""
import re
from dataclasses import dataclass

from . import facts, grid
from .clue_review import STOP
from .normalization import normalize

# Function words, attribution, calendar words and generic reporting phrases cannot
# by themselves identify a concrete entity or event. No puzzle answers are supplied.
IGNORE = STOP | set("""
more than less into under over says due top most two three four five six seven eight nine ten
news reports sources source times broadcaster said says according india indian now they now
january february march april may june july august september october november december
monday tuesday wednesday thursday friday saturday sunday
also still year date next last day week month today yesterday one their time would had even
other those where another after some several because more against many before below
won leading ban sign wins set level big free dies advance lead host have them has hit ahead
beat leads million billion crore lakh here said up short high the more countries game games
""".split())


@dataclass(frozen=True)
class Option:
    article: object
    answer: str
    kind: str
    ids: tuple
    score: float

    @property
    def candidate(self):
        # Minimal common interface with grid.Entry. No clue exists until after search.
        return self

    @property
    def story(self):
        return str(self.article.source.url)

    @property
    def topic(self):
        return self.article.topic

    @property
    def evidence(self):
        index = facts.sentences(self.article)
        return [index[i][2] for i in self.ids]


def extract(article):
    index = facts.sentences(article)
    title = set(re.findall("[a-z]+", article.source.title.lower()))
    occurrences = {}
    for i, (_, _, sentence) in index.items():
        for m in re.finditer(r"\b[A-Za-z]{3,9}\b", sentence):
            word = m.group()
            if word.lower() in IGNORE or re.match(r" (?:Times|News|Profit)\b", sentence[m.end():]) or re.search(r"(?:NDTV|The Indian|The) $",sentence[:m.start()]) or word.isupper() or (m.start() == 0 and word.lower() not in title):
                continue
            occurrences.setdefault(normalize(word), []).append((i, word))
    options = []
    for answer, hits in occurrences.items():
        lower = answer.lower()
        kind = "common" if any(w.islower() for _, w in hits) else "name"
        if lower not in title and (kind == "common" or len(hits) < 2):
            continue
        if kind == "common" and lower.endswith(("ing", "ed", "ly")):
            continue
        ids = list(dict.fromkeys(i for i, _ in hits))
        if any(re.search(r"\b" + answer + r"\b", index[i][2], re.I) for i in ids):
            ids.sort(key=lambda i: (len(index[i][2]) > 215, i))
            score = (4 * (lower in title) + min(3, len(ids)) + (kind == "name")
                     + (4 <= len(answer) <= 7) - (len(index[ids[0]][2]) > 220))
            options.append(Option(article, answer, kind, tuple(ids[:2]), score))
    return sorted(options, key=lambda o: (-o.score, o.ids[0], o.answer))


def shortlist(articles):
    options = []
    for a in articles:
        choices = extract(a)
        for kind, maximum in (("name", 1), ("common", 1)):
            options.extend([p for p in choices if p.kind == kind][:maximum])
    return options


def separate(left, right):
    """Allow the one repeated story only for disjoint explicitly anchored facts."""
    if left.story != right.story or set(left.ids) & set(right.ids):
        return False
    if any(re.search(r"\b" + other.answer + r"\b", " ".join(o.evidence), re.I)
           for o, other in [(left, right), (right, left)]):
        return False
    markers = [set(re.findall(r"\b(?:\d+|[A-Z][a-z]+)\b", " ".join(o.evidence)))
               - {o.answer.title()} for o in (left, right)]
    return bool(markers[0] - markers[1] and markers[1] - markers[0])


def arrange(pool, seed):
    """Try eight stories before allowing at most one non-overlapping second entry."""
    try:
        return grid.arrange(pool, seed, max_nodes=35000)
    except ValueError:
        return grid.arrange(pool, seed, max_nodes=35000, distinct_facts=separate)
