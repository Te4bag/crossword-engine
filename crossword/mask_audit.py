"""Offline only. Deterministic sentence masks and evaluation against archived development decisions."""
import csv
import itertools
import json
import re
from collections import Counter, defaultdict

import check_puzzle

from . import facts, learning
from .budget import load
from .contracts import Word
from .game import LIMITS
from .news import DEV_DAY
from .normalization import articles, normalize
from .ranking_audit import OUT
from .storage import ROOT, fingerprint, local

ARCHIVE = ROOT / "results"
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


def index_contexts(corpus):
    index = defaultdict(set)
    for article in corpus:
        if article.source.published_date != DEV_DAY:
            raise ValueError("Only the cached development day is eligible")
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


def propose(article, answer, index):
    """Inspect source order. One proposal maximum. No lookup of any audit labels."""
    if article.source.published_date != DEV_DAY:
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


def datasets():
    """Negative pair labels cannot identify a surviving individual clue."""
    groups = defaultdict(list)
    b2 = load(ARCHIVE/"b2/candidates.json")["reviews"]
    for g in b2:
        for pair in g["pairs"]:
            groups["b2"].append((g["review_id"],g["source"],pair["answer"],2 if pair["accepted"] else None))
        for exclusion in g["contract_rejections"]:
            if exclusion["original"]:
                groups["b2_structural"].append((g["review_id"],g["source"],exclusion["original"]["answer"],None))
    for k,r in load(ARCHIVE/"b4a/source_audit.json").items():
        groups["b4a"].append((k,r["source"],r["answer"],2 if r["decision"]=="pass" else None))
    for b in load(ARCHIVE/"b4a1/normalized.json").values():
        for r in b["objects"]:
            if r["status"]=="recovered":
                groups["casing"].append((r["row"],r["source"],r["normalized"],len(r["retained"])))
            elif r["status"]=="structural":
                try:
                    word = normalize(r["original"])
                except ValueError:
                    continue  # No valid single-word entry to mask
                groups["b4a_structural"].append((r["row"],r["source"],word,None))
    for n in (1,2):
        valid = load(ARCHIVE/"b4a1/summary.json")[f"fresh{n}"]["audited"]
        for k,r in load(ARCHIVE/f"b4a1/fresh{n}.json")["rows"].items():
            groups[f"fresh{n}"].append((k,r["source"],r["answer"],len(valid[k])))
    return groups


def proposals(corpus):
    index = index_contexts(corpus)
    raw = {}
    rows = []
    for group, objects in datasets().items():
        for ref, url, word, retained in objects:
            if retained == 2:
                continue
            identity = (url,word)
            if identity not in raw:
                a = next(a for a in corpus if str(a.source.url)==url)
                item = propose(a,word,index)
                raw[identity] = dict(answer=word,source=url,topic=a.topic,
                                     signature=fingerprint([url,word,item]), **item)
            rows.append(dict(group=group, ref=ref, retained=retained, **raw[identity]))
    return rows


def headline_check(article, row):
    """Secondary diagnostic. Require an adjacent content token in both source fields."""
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


def export(name, data):
    local(OUT/name).write_text(json.dumps(data,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")


def adjudicate(rows):
    """Evaluation join only. Do not use these labels to generate, rank or retry a mask."""
    with (OUT/"source_review.csv").open(encoding="utf-8",newline="") as f:
        labels = {r["id"]:r for r in csv.DictReader(f)}
    emitted = {r["signature"] for r in rows if r["clue"]}
    if len(labels) != len(emitted) or set(labels) != {s[:7] for s in emitted}:
        raise ValueError("Unreviewed or changed proposals")
    for r in rows:
        if not r["clue"]:
            r["audit"] = "filtered"
            continue
        label = labels[r["signature"][:7]]
        if label["answer"] != r["answer"]:
            raise ValueError("Source audit mismatch")
        r["audit"] = label["judgment"]


def counts(rows):
    valid = [r for r in rows if r["audit"]=="pass"]
    return dict(total=len(rows), emitted=sum(bool(r["clue"]) for r in rows),
                decisions=Counter(r["audit"] for r in rows),
                distinct_valid=len({r["signature"] for r in valid}),
                sources=len({r["source"] for r in valid}),
                no_generated=sum(r["retained"]==0 for r in rows),
                recovered_empty=sum(r["retained"]==0 for r in valid))


def audit_grid(n, proposals, corpus):
    """Counterfactual using pre-existing individual source decisions, never machine-only deployment."""
    name = f"fresh{n}"
    data = load(ARCHIVE/f"b4a1/{name}.json")
    original = load(ARCHIVE/"b4a1/summary.json")[name]["audited"]
    masks = {r["ref"]:r for r in proposals if r["group"]==name and r["audit"]=="pass"}
    sources = {str(a.source.url):a for a in corpus}
    pool = tuple(sources[r["source"]] for r in data["rows"].values())
    topics = Counter(a.topic for a in pool)
    if len({str(a.source.url) for a in pool})!=8 or any(topics[t]<2 for t in
            ("sports","entertainment","current_affairs")):
        raise ValueError("Source usage or topic violation")
    options, words, diagnostics = {}, [], {}
    for k, r in data["rows"].items():
        a = sources[r["source"]]
        options[k] = {s:data["variants"][k][s] for s in original[k]}
        if not options[k] and k in masks:
            mask = masks[k]
            if (mask["answer"],mask["source"]) != (r["answer"],r["source"]):
                raise ValueError("Mask belongs to another entry")
            options[k]["mask"] = mask["clue"]
        w = dict(id=k, answer=r["answer"], source=a.source.model_dump(mode="json"),
                 topic=a.topic, row=r["row"], col=r["col"], direction="down" if r["down"] else "across")
        words.append(w)
        if "mask" in options[k]:
            clue = options[k]["mask"]
            evidence = a.body[mask["start"]:mask["end"]]
            word = Word(**w,clue=clue)
            diagnostics[k] = dict(answer=word.answer, clue=clue, source=mask["source"],
                exposure={p:learning.features(word,pool,p,"direct",clue,0,evidence) for p in LIMITS})
    assignments, safe = 0, 0
    cross_mentions = set()
    for variant in itertools.product(*[list(v) for v in options.values()]):
        placed = [dict(w,clue=options[w["id"]][s]) for w,s in zip(words,variant,strict=True)]
        errors = check_puzzle.check(dict(puzzle_id="counterfactual-layout", news_date=DEV_DAY.isoformat(),
            grid=data["grid"], words=placed, plays=[dict(persona=p, attempts=[], gave_up=False,
            words_solved=0) for p in LIMITS]))
        if errors:
            raise ValueError(errors)
        leaks = {(w["id"],s,v["answer"]) for w,s in zip(placed,variant,strict=True) for v in words
                 if v["id"]!=w["id"] and re.search(r"\b"+v["answer"]+r"\b",w["clue"],re.I)}
        cross_mentions.update(leaks)
        assignments += 1
        safe += not leaks
    return dict(automatic_empty=[k for k,v in data["variants"].items() if not v],
                original_coverage=sum(bool(v) for v in original.values()), topics=topics,
                coverage=sum(bool(v) for v in options.values()), adjustable=sum(len(v)==2 for v in options.values()),
                fixed=sum(len(v)==1 for v in options.values()), masks=diagnostics, assignments=assignments,
                cross_mentions=sorted(cross_mentions), assignments_without_cross_mentions=safe)


def main():
    corpus = articles()
    rows = proposals(corpus)
    sources = {str(a.source.url):a for a in corpus}
    known_good = {(url,word) for objects in datasets().values() for _,url,word,count in objects if count}
    for row in rows:
        row["headline_supported"] = headline_check(sources[row["source"]],row)
        row["has_retained_generation"] = (row["source"],row["answer"]) in known_good
    adjudicate(rows)
    groups = {name:counts([r for r in rows if r["group"]==name]) for name in datasets()}
    # Pool repeated source-answer proposals only once. Use the best documented
    # surviving generated coverage, leaving pair-only observations unknown.
    unique = {}
    for row in rows:
        sig = row["signature"]
        if sig not in unique or (row["retained"] is not None and
                (unique[sig]["retained"] is None or row["retained"] > unique[sig]["retained"])):
            unique[sig] = row
    unique = list(unique.values())
    possible = [r for r in unique if not r["has_retained_generation"] and r["audit"]=="pass"]
    result = dict(groups=groups, unique=counts(unique), without_known_good=len(possible),
                  known_empty_recovered=sum(r["retained"]==0 for r in possible),
                  headline_subset=counts([r for r in unique if r["headline_supported"]]),
                  headline_by_group={name:counts([r for r in rows if r["group"]==name and r["headline_supported"]])
                                     for name in groups},
                  grids=[audit_grid(n,rows,corpus) for n in (1,2)])
    export("proposals.json",rows)
    export("recovery.json",result)
    print("Reviewed",len(unique),"distinct answer and source combinations")
    for g in result["grids"]:
        print("Coverage",g["coverage"],"adjustable",g["adjustable"],"fallbacks",len(g["masks"]))


if __name__ == "__main__":
    main()
