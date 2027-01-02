"""Development replay only. No reference judgments or reviewer decisions enter selection."""
import csv
import re
from collections import Counter, defaultdict

from . import facts, fixtures, safeguards
from .budget import load
from .clue_review import tokens
from .evidence_pool import identity
from .normalization import STYLES, normalize
from .storage import ROOT, RUNS, fingerprint

RESULTS = ROOT/"results"


def inventory(corpus):
    """Yield individual text slots, including repairs, original rejections and missing raw text."""
    rows, missing = [],Counter()
    def add(group,url,pair):
        for style in STYLES:
            rows.append((group,url,pair["answer"],style,pair[style]))
    for c in fixtures.cases(corpus):
        add("hand_fixture",str(c.article.source.url),c.model_dump())
    for article in corpus:
        url = str(article.source.url)
        path = RUNS/"b1c6/passages"/(fingerprint(url)[:16]+".json")
        if path.exists():
            data = load(path)
            missing["passages"] += len(data["rejected"])
            for p in data["accepted"]:
                add("passages",url,p)
    for g in load(RESULTS/"b2/candidates.json")["reviews"]:
        for p in g["pairs"]:
            add("b2",g["source"],p)
        for r in g["contract_rejections"]:
            if r["original"]:
                add("b2",g["source"],r["original"])
            else:
                missing["b2"] += 1
    with (RESULTS/"b3b/generation.csv").open(encoding="utf-8",newline="") as f:
        for p in csv.DictReader(f):
            add("b3b",p["source"],p)
    for g in load(RESULTS/"b3b/generation_contract.json"):
        for p in g["rejected_objects"]:
            add("b3b",g["source"],p)
    for n in (1,2):
        for p in load(RESULTS/f"b4a/build{n}.json")["candidates"]:
            add("b4a",p["source"],p)
    for group,builds in [
            ("b4a1",[load(RESULTS/f"b4a1/fresh{n}.json") for n in (1,2)]),
            ("jan2",load(RESULTS/"jan2/fresh.json")["builds"])]:
        for build in builds:
            for row in build["rows"].values():
                for field in ("original","variants"):
                    for style, v in row[field].items():
                        rows.append((group,row["source"],row["answer"],style,v.get("text")))
    return rows, missing


def support_for(answer, clue, article):
    """A conservative extractive subset of optional LLM wording. Never rely on a pair verdict."""
    if not 6<=len(clue.split())<=26 or len(clue)>175:
        return None
    if re.search(r"\b(that same|the same|this|those|these|their|his|her)\b",clue,re.I):
        return None
    # Retain ordered anchors. Allow at most two paraphrase terms, while rejecting
    # additions that change attribution, modality, tense or the requested role.
    terms = re.findall(r"[a-z0-9]+",clue.lower())
    significant = [w for w in terms if w in tokens(clue)]
    for n,(_,_,sentence) in facts.sentences(article).items():
        if not safeguards.contains(sentence,answer) or safeguards.reasons(answer,clue,sentence,{}):
            continue
        source = tokens(sentence)
        extra = tokens(clue)-source
        critical = safeguards.FEATS | safeguards.RELATIONS | {"faced","hosted","warned","host",
            "actor","character","father","mother","surname","region","country","state","brother"}
        if (len(significant)<3 or len(extra)>2 or extra & critical
                or any(w.endswith(("ed","ing")) for w in extra)):
            continue
        names = re.findall(r"\b[A-Z][a-zA-Z0-9]+\b",clue)
        if any(w.lower() in extra for w in names[1:]):
            continue
        stream = iter(re.findall(r"[a-z0-9]+",sentence.lower()))
        if not all(w in stream for w in significant if w in source):
            continue
        if any(safeguards.contains(clue,w)!=safeguards.contains(sentence,w)
               for w in ("never","not","no","may","might","could","would","will","allegedly")):
            continue
        if re.search(r"\b[A-Z][a-z]+ "+answer+r"\b|\b"+answer+r" [A-Z][a-z]+\b",
                     sentence.replace(answer.title(),answer)) and not safeguards.PART.search(clue):
            continue
        # Require an explicit gap or an identifying anchored event and a single
        # sentence containing all the distinguishing details.
        anchors = (tokens(clue) & source) - safeguards.BOILERPLATE
        if len(anchors)<2:
            continue
        matches = [s for _,_,s in facts.sentences(article).values() if anchors<=tokens(s)]
        if len(matches)==1:
            return n
    return None


def screen(corpus):
    articles = {str(a.source.url):a for a in corpus}
    rows,missing = inventory(corpus)
    accepted, ledger, seen = defaultdict(list), [],set()
    for group,url,word,style,text in rows:
        item = dict(origin=group,source=url,answer=word,style=style,text=text)
        ledger.append(item)
        if not text:
            item["status"]="empty"
            continue
        try:
            answer = normalize(word)
        except ValueError:
            item["status"]="shape"
            continue
        ref = identity(url,answer)
        item["ref"]=ref
        key = ref,style," ".join(text.casefold().split())
        if key in seen:
            item["status"]="duplicate"
            continue
        seen.add(key)
        n = support_for(answer,text,articles[url])
        if not n:
            item["status"]="no_independent_support"
            continue
        item.update(status="supported",sentence=n)
        if group!="hand_fixture":
            accepted[ref].append(dict(clue=text,style=style,sentence=n,origin=group))
    return accepted, dict(missing_pair_objects=missing, variants=ledger,
                          counts=Counter(r["status"] for r in ledger),
                          slots=Counter(r["origin"] for r in ledger))
