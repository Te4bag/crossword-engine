"""Offline evidence-first candidate construction. No provider, audit labels or player data."""
import re
from collections import Counter, defaultdict

from . import facts, grid, local_pool, masking, safeguards
from .clue_review import STOP, tokens
from .storage import fingerprint

SKIP = local_pool.IGNORE | set("""
according told said source sources times news hindu ndtv express profit reports reported
economic hindustan morning daily updated online platform section edition official confirmed will have has were last since
being some making named along over when time five must took made most first year than
high court home team title single second record reached still does such state former
get gets holds orders brings joins moves enters probing big veteran man woman men new
chief president judge justice captain shared wins death dies site agency reports
""".split())
CUE_SKIP = STOP | {"the","news","said","times","reports","reported","source","also"}
DEPENDENT = re.compile(
    r"^(?:source \d|according to reports|the (?:series|remarks|show|case|"
    r"win|additions|appeal|story|project|move|report|programme|court|petition|minister|pair|actor|"
    r"accused|two|man|woman|complaint|company|order|agreement|five)\b)|"
    r"\b(?:these|those|same|that day|that period|then|meanwhile|another|previously|subsequently|also)\b", re.I)
ATTRIBUTION = re.compile(r"\b(?:Times|News|Express|NDTV|Reuters|ESPN|PTI|Source \d+)\b")


def identity(url, answer):
    return fingerprint([url,answer])[:16]


def adjacent_index(corpus):
    """Record competing one-token fills for adjacent phrase anchors, in both directions."""
    index = defaultdict(set)
    for a in corpus:
        for sentence in [a.source.title, *(s for _,_,s in facts.sentences(a).values())]:
            words = masking.TOKEN.findall(sentence)
            for left,right in zip(words, words[1:]):
                index[-1,left.lower()].add(right.upper())
                index[1,right.lower()].add(left.upper())
    return index


def anchors(sentence, match, headline, index):
    """An unambiguous adjacent proper name, or a repeated headline phrase."""
    left = re.search(r"\b([A-Za-z0-9]+)\s+$",sentence[:match.start()])
    right = re.match(r"^\s+([A-Za-z0-9]+)\b",sentence[match.end():])
    answer = match.group()
    for side,other in ((-1,left),(1,right)):
        if not other:
            continue
        word = other[1]
        if (word.lower() in SKIP or word in masking.CALENDAR or len(word)<2
                or index[side,word.lower()] != {answer.upper()}):
            continue
        phrase = word+" "+answer if side==-1 else answer+" "+word
        if safeguards.contains(headline,phrase):
            return "headline_phrase"
        if (word[0].isupper() and answer[0].isupper() and
                word.lower() not in safeguards.BOILERPLATE and not ATTRIBUTION.search(phrase)):
            return "name_part"
    return None


def headline_masks(article):
    """Expose an exact missing word only when a body passage repeats its phrase."""
    title = article.source.title
    if not 6 <= len(title.split()) <= 20 or DEPENDENT.search(title):
        return
    words = list(masking.TOKEN.finditer(title))
    for i,m in enumerate(words):
        raw = m.group()
        if (not re.fullmatch("[A-Za-z]{3,9}",raw) or raw.lower() in SKIP or raw.isupper()
                or raw in masking.CALENDAR or raw.lower().endswith(("ed","ing","ly"))
                or title[m.end():].startswith("-") or title[:m.start()].endswith("-")):
            continue
        answer = raw.upper()
        clue = title[:m.start()]+masking.BLANK+title[m.end():]
        if (answer in re.sub("[^A-Z]", "",clue.upper()) or
                (len(raw)>3 and raw.endswith("s") and safeguards.contains(clue,raw[:-1]))):
            continue
        # Require an adjacent cue with a single observed same-length fill.
        for j in (i-1,i+1):
            if not 0<=j<len(words):
                continue
            cue = words[j].group()
            if cue.lower() in CUE_SKIP or cue in masking.CALENDAR or cue.isdigit():
                continue
            phrase = title[min(m.start(),words[j].start()):max(m.end(),words[j].end())]
            if not re.fullmatch(r"\w+ \w+",phrase):
                continue
            if raw.islower() and j>i:
                continue
            for n,(start,end,sentence) in facts.sentences(article).items():
                if not safeguards.contains(sentence,phrase):
                    continue
                shared = tokens(clue) & tokens(sentence)
                if not shared - {cue.lower()} or safeguards.lacks_event_context(answer,clue,title):
                    continue
                yield answer, dict(clue=clue, sentence=n, start=start, end=end,
                                   fill=raw, anchor="headline_blank", cue=cue, side=j-i)
                break


def candidates(corpus):
    """Keep verbatim, one-blank sentences. Every offer can be reconstructed exactly."""
    context = masking.index_contexts(corpus, day=corpus[0].source.published_date)
    neighbors = adjacent_index(corpus)
    rejected = Counter()
    catalog = {}
    for a in corpus:
        url = str(a.source.url)
        headline = a.source.title
        for answer,v in headline_masks(a):
            rivals = {w for w in neighbors[v["side"],v["cue"].lower()] if len(w)==len(answer)}
            if rivals != {answer}:
                rejected["headline_rival"] += 1
                continue
            row = catalog.setdefault(identity(url,answer),dict(source=url, topic=a.topic, answer=answer,
                kind="common" if v["fill"].islower() else "name", headline=True, masks=[]))
            if not any(p["clue"]==v["clue"] for p in row["masks"]):
                row["masks"].append(v)
        for n,(start,end,sentence) in facts.sentences(a).items():
            if sentence != a.body[start:end]:
                raise ValueError("Invalid source offsets")
            if (DEPENDENT.search(sentence) or len(sentence)>175 or len(sentence.split())>26
                    or re.search(r"[“”\"]|\b(?:he|she|they|them|his|her|their)\b",sentence,re.I)):
                rejected["sentence_context_or_length"] += 1
                continue
            for m in re.finditer(r"\b[A-Za-z]{3,9}\b",sentence):
                raw = m.group()
                answer = raw.upper()
                if (raw.lower() in SKIP or raw.isupper() or raw in masking.CALENDAR
                        or raw.lower().endswith(("ing","ed","ly")) and raw.islower()):
                    continue
                status = masking.screen(sentence, answer, context)
                if status != "eligible":
                    rejected[status] += 1
                    continue
                clue = sentence[:m.start()] + masking.BLANK + sentence[m.end():]
                if clue.replace(masking.BLANK,raw)!=sentence:
                    raise ValueError("Changed source role or wording")
                anchor = anchors(sentence,m,headline,neighbors)
                in_title = safeguards.contains(headline,answer)
                if not anchor and in_title:
                    # An exact event, statistic and headline answer must coincide.
                    shared = tokens(clue) & tokens(headline)
                    named = {t.lower() for t in masking.TOKEN.findall(clue)
                             if t[0].isupper() and t not in masking.CALENDAR}
                    if (named & shared - safeguards.BOILERPLATE and
                            safeguards.numbers(clue) & safeguards.numbers(headline)
                            and (raw.istitle() or re.search(r"\d+\s+____\b",clue))):
                        anchor = "headline_event"
                    # A concrete noun slot can identify an event without sharing
                    # either immediate neighbour with the shorter headline.
                    if (raw.islower() and re.search(r"\b\w+ ____ (?:of|to)\b",clue)
                            and len(named - safeguards.BOILERPLATE)>=2
                            and safeguards.numbers(clue) and len(shared)>=2):
                        anchor = "event_noun"
                if clue.lower().startswith("under the ") and anchor!="event_noun":
                    continue
                if not anchor or safeguards.lacks_event_context(answer,clue,sentence):
                    rejected["insufficient_context"] += 1
                    continue
                if ATTRIBUTION.search(sentence) and re.search(
                        r"____ (?:Times|News|Express|Profit|reported|said)|(?:The|Indian) ____ reported",clue):
                    rejected["attribution"] += 1
                    continue
                ref = identity(url,answer)
                row = catalog.setdefault(ref,dict(source=url, topic=a.topic, answer=answer,
                    kind="common" if raw.islower() else "name", headline=in_title, masks=[]))
                if raw.islower():
                    row["kind"] = "common"
                row["masks"].append(dict(clue=clue, sentence=n, start=start, end=end,
                                         fill=raw, anchor=anchor))
    for row in catalog.values():
        row["masks"].sort(key=lambda x:(x["anchor"]=="headline_blank",x["anchor"]=="headline_event",
                                       len(x["clue"]),x["start"]))
    return catalog, rejected


def safe_for_grid(clue, answers):
    return not any(safeguards.contains(clue, answer) for answer in answers)


def options_for(layout, catalog):
    answers = {p.entry.answer for p in layout}
    result = {}
    for p in layout:
        ref = identity(p.entry.story,p.entry.answer)
        mask = next((v for v in catalog[ref]["masks"] if safe_for_grid(v["clue"],answers)), None)
        if not mask:
            return None
        result[ref] = mask
    return result


def shared_grids(corpus, catalog, seed, additions):
    """Two seeded draws each from visible, mixed and less visible answer sets."""
    articles = {str(a.source.url):a for a in corpus}
    pool = [local_pool.Option(articles[r["source"]],r["answer"],r["kind"],
                              (r["masks"][0]["sentence"],),0) for r in catalog.values()]
    titles = [a.source.title for a in corpus]
    visible = {o.answer for o in pool if any(safeguards.contains(t,o.answer) for t in titles)}
    hidden_sources = {o.story for o in pool if o.answer not in visible}
    groups = {"headline":[o for o in pool if o.answer in visible],
              "mixed":pool, "body_priority":[o for o in pool if o.answer not in visible
                  or o.story not in hidden_sources or o.kind=="common"]}
    seen, layouts, searches = set(), [], []

    def eligible(layout):
        signature = tuple(sorted(p.entry.answer for p in layout))
        return signature not in seen and options_for(layout, catalog) is not None

    for j,(group, options) in enumerate(groups.items()):
        for offset in range(2):
            draw = seed + 2*j + offset
            search = dict(group=group, seed=draw, pool=len(options))
            searches.append(search)
            # Prefer a contrasting style on the second draw when it exists.
            # Keep the ordinary first result if the preference is infeasible.
            first = []
            attempted = set()
            def contrast(layout):
                key = tuple(sorted(p.entry.story+"#"+p.entry.answer for p in layout))
                if key in attempted:
                    return False
                attempted.add(key)
                if not eligible(layout):
                    return False
                if not first:
                    first.append(layout)
                answers = {p.entry.answer for p in layout}
                return any(v["style"]=="indirect" and safe_for_grid(v["clue"],answers)
                           for p in layout for v in additions.get(identity(p.entry.story,p.entry.answer),[]))
            try:
                prefer = offset and any(v["style"]=="indirect" for o in options
                    for v in additions.get(identity(o.story,o.answer),[]))
                search["prefer_variant"] = bool(prefer)
                layout = grid.arrange(options, draw, max_nodes=35000, eligible=contrast if prefer else eligible)
            except (grid.SearchLimit,ValueError) as e:
                if isinstance(e,ValueError) and not str(e).startswith("No legal eight-story"):
                    raise
                search["stop"]="node_limit" if isinstance(e,grid.SearchLimit) else "exhausted"
                if not first:
                    search["result"]="no_grid"
                    continue
                top,left,h,w=grid.bounds(first[0])
                layout=tuple(grid.Placement(p.entry,p.row-top+(9-h)//2,p.col-left+(9-w)//2,p.down)
                             for p in first[0])
            signature = tuple(sorted(p.entry.answer for p in layout))
            seen.add(signature)
            masks = options_for(layout, catalog)
            board, entries = grid.render(layout)
            positions = {}
            for k,p in entries.items():
                ref = identity(p.entry.story,p.entry.answer)
                positions[k] = dict(ref=ref, answer=p.entry.answer, source=p.entry.story,
                    topic=p.entry.article.topic, kind=p.entry.kind, down=p.down,
                    row=p.row+1, col=p.col+1, mask=masks[ref])
            search["result"] = fingerprint([board,positions])[:12]
            layouts.append(dict(id=search["result"], group=group, grid=list(board), rows=positions))
    return layouts, searches
