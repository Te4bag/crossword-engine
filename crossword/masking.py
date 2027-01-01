"""One source-bound mask per entry, shared by the diagnostic and guarded generation."""
import re
from collections import Counter, defaultdict

from . import facts, learning
from .normalization import normalize
from .news import DEV_DAY

TOKEN = re.compile(r"\b[A-Za-z0-9]+\b")
BLANK = "____"
# Reject fragments and dependence on a preceding sentence. No editing around a defect.
DEPENDENT = re.compile(r"^(?:he|she|they|it|we|this|that|these|those|his|her|its|their|there|"
                       r"also|but|and|while|however|meanwhile|the same|the remarks|the move|"
                       r"the report|the film|the deal|the team|the match)\b", re.I)
CALENDAR = set("Monday Tuesday Wednesday Thursday Friday Saturday Sunday January February March "
               "April May June July August September October November December".split())


def window(words, i):
    # Four surrounding tokens. Shift the context inward at either sentence boundary.
    start = min(max(0, i-2), len(words)-5)
    return tuple(words[start:i]), tuple(words[i+1:start+5])


def index_contexts(corpus, *, day=DEV_DAY):
    index = defaultdict(set)
    for article in corpus:
        if article.source.published_date != day:
            raise ValueError("Wrong source day or mixed development day")
        for _,_,sentence in facts.sentences(article).values():
            words = TOKEN.findall(sentence.upper())
            if len(words) >= 5:
                for i,word in enumerate(words):
                    index[window(words,i)].add(word)
    return index


def screen(sentence, answer, index):
    hits = list(re.finditer(r"\b"+answer+r"\b", sentence, re.I))
    if len(hits) != 1:
        return "multiple_occurrences"
    match = hits[0]
    if re.search(r"[-/\w]$", sentence[:match.start()]) or re.match(r"[-/\w]", sentence[match.end():]):
        return "partial_token"
    text = sentence[:match.start()] + BLANK + sentence[match.end():]
    if answer in re.sub("[^A-Z]", "", text.upper()):
        return "answer_leak"
    if len(answer) > 3 and answer.endswith("S") and re.search(r"\b"+answer[:-1]+r"\b",text,re.I):
        return "stem_leak"
    tokens = list(TOKEN.finditer(sentence))
    if not (7 <= len(sentence.split()) <= 30 and len(sentence) <= 200
            and sentence[0].isupper() and sentence.endswith(".") and sentence.count(",") <= 3
            and not re.search(r"https?://|[\[\]#|_;]|\.\.\.", sentence)
            and sentence.count("(") == sentence.count(")")):
        return "readability"
    if DEPENDENT.match(sentence):
        return "context"
    if (re.search(r",\s*(?:and\s+|or\s+)?____(?:,| and | or )", text, re.I)
            or re.search(r"____,\s*\w+,\s*\w+", text)):
        return "list_slot"
    anchors = {w for w in TOKEN.findall(text) if (w.isdigit() or w[0].isupper())
               and w not in CALENDAR and w.casefold() not in learning.STOP_WORDS}
    if len(anchors) < 2:
        return "few_anchors"
    i = next(i for i,t in enumerate(tokens) if t.span() == match.span())
    words = [t.group().upper() for t in tokens]
    if index[window(words,i)] != {answer}:
        return "competing_fill"
    return "eligible"


def propose(article, answer, index, *, day=DEV_DAY):
    """Inspect source order. One proposal maximum. No lookup of any audit labels."""
    if article.source.published_date != day:
        raise ValueError("Wrong source day")
    answer = normalize(answer)
    term = re.compile(r"\b"+answer+r"\b",re.I)
    outcomes = Counter()
    for n,(start,end,sentence) in facts.sentences(article).items():
        if not term.search(sentence):
            continue
        if sentence != article.body[start:end]:
            raise ValueError("Evidence offset mismatch")
        decision = screen(sentence,answer,index)
        outcomes[decision] += 1
        if decision == "eligible":
            found = term.search(sentence)
            clue = term.sub(BLANK,sentence,count=1)
            if clue.replace(BLANK,found.group()) != article.body[start:end]:
                raise ValueError("Failed reconstruction")
            return dict(clue=clue, start=start, end=end, sentence=n, checked=dict(outcomes))
    return dict(clue=None, checked=dict(outcomes) or {"absent":1})


def headline_check(article, row):
    """Require an adjacent content token in both source fields."""
    if not row["clue"]:
        return False
    sentence = article.body[row["start"]:row["end"]]
    answer = row["answer"].lower()
    def anchors(text):
        words = TOKEN.findall(text.lower())
        return {(side,words[i+side]) for i,w in enumerate(words) if w==answer
                for side in (-1,1) if 0 <= i+side < len(words)
                and words[i+side] not in learning.STOP_WORDS and words[i+side]!=answer}
    return bool(anchors(sentence) & anchors(article.source.title))
