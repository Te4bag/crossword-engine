"""Deterministic post-review checks. No labels, guesses, model calls or learned weights."""
import re
from collections import Counter
from copy import deepcopy

from . import facts, masking
from .clue_review import tokens
from .normalization import normalize

# Reject explicit definition detours, unsupported relationships and changes of role.
OUTSIDE = re.compile(
    r"\b(?:meaning|means|etymology|literally|synonym|variant spellings|word for|"
    r"also a word|shares? (?:its |a )?name with|often associated with|known for|commonly used)\b", re.I)
CONTEXT = re.compile(
    r"^(?:he|she|they|it|his|her|their)\b|\b(?:the same (?:game|match|event|case|story)|"
    r"the claim|this incident|one of|listed among|mentioned before|listed after|"
    r"(?:mentioned|listed) alongside)\b", re.I)
PART = re.compile(r"\b(?:first name|given name|last name|surname|family name|"
                  r"first word|second word|last word|prefix|suffix|name part)\b|_{2,}", re.I)
UNIT = re.compile(r"\b\d+(?:[.,]\d+)?\s+([a-z]+)\b")
NUM = re.compile(r"\d+(?:[.,]\d+)*")
RELATIONS = set("daughter son father mother husband wife brother sister uncle aunt spouse widow".split())
TENTATIVE = re.compile(r"\b(?:may(?!\s+\d)|might|possible|possibly|expected|likely|reportedly|unconfirmed)\b",re.I)
GENERIC = set("report reports story news game games sports sport team side film movie star match year "
              "years actor actress series show season official player city police station said part "
              "same time case person first following".split())
MONTHS = {m.lower() for m in masking.CALENDAR}

# A role, a feat and its magnitude can all be true of many different events.
# Look for the event in the wording itself, even if the judge reported no rival.
FEATS = set("""won win wins winning winner winners victory defeated beat beating lost scored
scores scoring took takes taking claimed claims claiming bagged secured led leading reached
achieved broke record earned collected grossed ranked topped finished clinched awarded
captured medal medals champion champions goals wickets runs points figures tally margin
sales sold earnings rose fell grew dropped surged climbed doubled tripled increased decreased
percentage percent total rate target announced approved signed launched unveiled passed
arrested sentenced ruled dismissed""".split())
EVENTS = set("""match matches tournament contest competition championship race innings chase
final finals round season game event fixture decider opener series test odi
hearing trial case attack accident incident election vote deal agreement meeting summit
ceremony release debut awards award launch ruling judgment concert premiere""".split())
BOILERPLATE = GENERIC | MONTHS | FEATS | EVENTS | set("""
bowler pacer batsman batter striker captain opener scorer athlete runner team side squad
coach club country hosts visitors minister president leader judge court company director
artist singer performer winner loser local national international domestic world cup
league first second third fourth last early late opening closing losing today
yesterday tomorrow this these those recent latest day days week month time minutes
one two three four five six seven eight nine ten eleven twelve hundred thousand million
billion crore lakh rs usd inr am pm ist per cent total number amount score run wicket
goal point gold silver bronze points prize record best highest lowest new ever career
top consecutive straight single double overall home away deciding successful
defence defeat result stage made got set held hit gave gained
""".split())
EVENT_REFERENCE = re.compile(r"\b(?:the|that|this|their|its|a|an)\s+(?:\w+\s+){0,2}("
                             + "|".join(sorted(EVENTS)) + r")\b", re.I)


def lacks_event_context(answer, clue, support):
    """Require a shared name or a specific phrase beyond a statistic or event label."""
    words = set(re.findall(r"[a-z]+", clue.lower()))
    if not (numbers(clue) or words & FEATS or EVENT_REFERENCE.search(clue)):
        return False
    specific = tokens(clue) - BOILERPLATE - {answer.lower()}
    specific = {t for t in specific if t.isalpha() and len(t) >= 2}
    # A place, person, organisation or title must appear in the cited text.
    # Never count a date, a role or a bare competition format as that name.
    names = {w.lower() for w in re.findall(r"\b[A-Z][a-zA-Z]+\b", support)}
    if specific & names:
        return False
    # Named entities are not essential for a concrete story subject such as
    # "coastal flood barriers". Require two adjacent, non-generic source words.
    phrase = re.findall(r"[a-z]+", clue.lower())
    return not any(a in specific and b in specific and a != b
                   and re.search(rf"\b{a}[ \t-]+{b}\b", support, re.I)
                   for a,b in zip(phrase, phrase[1:]))


def contains(text, word):
    return re.search(r"\b"+re.escape(word)+r"\b", text, re.I) is not None


def numbers(text):
    return {x.replace(",","") for x in NUM.findall(text)}


def claims(clue, support):
    """Keep the asserted quantities, names and certainty tied to a common passage."""
    problems = []
    passages = support.splitlines()
    if numbers(clue) and not any(numbers(clue) <= numbers(s) for s in passages):
        problems.append("unsupported_number")
    if all(TENTATIVE.search(s) for s in passages) and not TENTATIVE.search(clue):
        problems.append("increased_certainty")
    # A grounded tail cannot rescue an unrelated definition before a comma.
    source = tokens(support)
    for clause in re.split(r"[,;]\s+",clue):
        terms = tokens(clause)
        if len(terms)>=5 and not (terms & source):
            problems.append("unsupported_clause")
            break
    for left,right in re.findall(r"\b([a-z]{3,})[-‑–]([a-z]{3,})\b",clue.lower()):
        if {left,right}.isdisjoint(source):
            problems.append("unsupported_compound")
            break
    # A sentence-initial verb plus a currency abbreviation is not a proper name.
    for name in re.findall(r"\b[A-Z][a-z]{2,}(?: [A-Z][a-z]{2,})+\b",clue):
        if any(not contains(support,part) for part in name.split()):
            problems.append("unsupported_name")
            break
    return problems


def name_problems(answer, clue, support):
    """Whole-name requests and ambiguous name parts need independent resolution."""
    group = re.compile(r"\b[A-Z][a-z]+(?:[ \t]+[A-Z][a-z]+){1,4}\b")
    # Test ambiguity in the passage identified by the clue. An unrelated
    # compound elsewhere in the article may contain the identical token.
    passages = [s for s in support.splitlines() if contains(s,answer)]
    best = max((len(tokens(s) & tokens(clue)) for s in passages), default=0)
    names = [m.group().split() for s in passages if len(tokens(s) & tokens(clue))==best
             for m in group.finditer(s) if contains(m.group(),answer)]
    if not names:
        return []
    if re.search(r"\b(surname|last name|family name)\b",clue,re.I) and all(
            parts[-1].upper()!=answer for parts in names):
        return ["wrong_name_position"]
    if PART.search(clue):
        return []
    for parts in names:
        index = next(i for i,w in enumerate(parts) if w.upper()==answer)
        if index and index+1 < len(parts) and re.search(
                rf"\b{parts[index-1]}\s+\w+\s+{parts[index+1]}\b",clue,re.I):
            return ["unmarked_name_substitution"]
        if any(len(w)==len(answer) and w.upper()!=answer and not contains(clue,w) for w in parts):
            return ["ambiguous_name_part"]
        if index and re.match(r"^(?:the |a )?(?:region|country|state|nation|team|side|place)\b",clue,re.I):
            if not contains(clue,parts[index-1]):
                return ["part_for_whole"]
    return []


def distinguishes(answer, clue, support, rival):
    """An explicit name position or a source phrase tied to the answer alone."""
    if contains(support, rival+" "+answer) and (
            re.search(r"\b(surname|last name|family name)\b",clue,re.I)
            or re.search(r"\bfollows\s+"+re.escape(rival)+r"\b",clue,re.I)):
        return True
    if contains(support, answer+" "+rival) and re.search(r"\b(first|given) name\b",clue,re.I):
        return True
    words = re.findall(r"\b[a-z]+\b",clue.lower())
    for i in range(len(words)-2):
        phrase = " ".join(words[i:i+3])
        if len(tokens(phrase)-GENERIC) < 2:
            continue
        matches = [s for s in support.splitlines() if contains(s,phrase)]
        if any(contains(s,answer) for s in matches) and not any(contains(s,rival) for s in matches):
            return True
    return False


def reasons(answer, clue, support, verdict):
    """Inspect an individual clue, independent of the verdict or its sibling's wording."""
    if not isinstance(clue,str) or not clue.strip():
        return ["no_text"]
    targets = tokens(clue)
    source = tokens(support)
    problems = []
    if answer in re.sub("[^A-Z]", "", clue.upper()):
        problems.append("answer_leak")
    if len(answer)>3 and answer.endswith("S") and contains(clue,answer[:-1]):
        problems.append("singular_leak")
    if not contains(support,answer):
        problems.append("missing_answer")
    problems.extend(claims(clue,support))
    if (targets & RELATIONS) - source:
        problems.append("unsupported_relationship")
    if OUTSIDE.search(clue):
        problems.append("outside_definition")
    if CONTEXT.search(clue):
        problems.append("unresolved_reference")
    if lacks_event_context(answer, clue, support):
        problems.append("insufficient_event_context")
    if not (targets & source) - {answer.lower()}:
        problems.append("missing_anchor")
    # A time and generic role alone cannot identify the particular news event.
    identifying = {t for t in targets & source if t.isalpha() and len(t)>2} - GENERIC - MONTHS
    if not identifying and not numbers(clue):
        problems.append("generic_description")
    if (re.match(r"^the (?:mother|father|man|woman|victim|suspect)\b",clue,re.I)
            and not set(re.findall(r"\b[A-Z][a-z]+\b",clue[1:])) - masking.CALENDAR):
        problems.append("unidentified_person")
    problems.extend(name_problems(answer,clue,support))
    if answer.lower() in UNIT.findall(support) and not re.search(r"\bunits?\b|_{2,}",clue,re.I):
        if re.search(r"\b(?:margin|amount|total|quantity|victory|price|prize|score|figure)\b",clue,re.I):
            problems.append("quantity_for_unit")
    for subject,role in re.findall(r"\b([A-Z][a-z]+(?: [A-Z][a-z]+)*) (?:plays|portrays) "
                                   r"([A-Z][a-z]+(?: [A-Z][a-z]+)*)",support):
        if (contains(role,answer) and re.match(r"^(?:the )?(actor|actress|performer)\b",clue,re.I)
                or contains(subject,answer) and re.match(r"^(?:the )?(character|role)\b",clue,re.I)):
            problems.append("performer_role_swap")
    # Test only the claimed exclusion for this clue. A number, event or name
    # in another clue is not evidence that this clue distinguishes its rival.
    rival = verdict.get("rival","")
    if rival and rival.upper()!="NONE":
        exclusion = tokens(verdict.get("exclusion",""))
        if (not (exclusion & targets & source) - tokens(rival) - {answer.lower()}
                and not distinguishes(answer,clue,support,rival)):
            problems.append("unsupported_exclusion")
        if numbers(verdict.get("exclusion","")) - numbers(clue):
            problems.append("borrowed_number")
    return list(dict.fromkeys(problems))


def assess(answer, clue, support, verdict, other_answers=()):
    answer = normalize(answer)
    objections = reasons(answer,clue,support,verdict)
    if clue and isinstance(clue,str) and any(contains(clue,w) for w in other_answers if w!=answer):
        objections.append("other_answer")
    status = verdict["status"]
    if status in ("pass","reject","structural","abstain"):
        result = "pass" if status=="pass" and not objections else "reject"
    else:
        result = "unavailable"
    return dict(status=result, upstream=status, reasons=objections)


def evidence(article, row):
    """Bind the generation context back to independently located source sentences."""
    if row["source"] != str(article.source.url) or row["topic"] != article.topic:
        raise ValueError("Incorrect source or topic")
    index = facts.sentences(article)
    ids = row["ids"]
    if not 1 <= len(ids) <= 2 or any(type(i) is not int or i not in index for i in ids):
        raise ValueError("Invalid evidence references")
    exact = [index[i][2] for i in ids]
    if exact != row["evidence"] or not any(contains(s,row["answer"]) for s in exact):
        raise ValueError("Changed evidence or ungrounded answer")
    return "\n".join(exact)


def fallback(article, answer, index, others):
    """One first-eligible mask only. Never rescan after failure of the headline check."""
    item = masking.propose(article,answer,index,day=article.source.published_date)
    if not item["clue"]:
        return dict(**item,status="filtered")
    if not masking.headline_check(article,dict(item,answer=answer)):
        return dict(**item,status="no_headline_anchor")
    sentence = article.body[item["start"]:item["end"]]
    if lacks_event_context(answer, item["clue"], sentence):
        return dict(**item,status="insufficient_event_context")
    if any(contains(item["clue"],w) for w in others if w!=answer):
        return dict(**item,status="other_answer")
    return dict(**item,status="pass")


def screen_grid(rows, corpus, *, recover=True):
    """Used before bounded repair and again after repair. Preserve upstream records."""
    sources = {str(a.source.url):a for a in corpus}
    if len(sources)!=len(corpus) or not {r["source"] for r in rows.values()} <= sources.keys():
        raise ValueError("Missing or duplicate corpus source")
    answers = [normalize(row["answer"]) for row in rows.values()]
    if len(set(answers)) != len(rows) or len(rows)!=8:
        raise ValueError("Expected eight distinct answers")
    if len({r["source"] for r in rows.values()})!=8:
        raise ValueError("Qualification requires eight distinct stories")
    topics = Counter(r["topic"] for r in rows.values())
    if any(topics[t]<2 for t in ("sports","entertainment","current_affairs")):
        raise ValueError("Insufficient topic coverage")
    index = masking.index_contexts(corpus,day=corpus[0].source.published_date)
    choices, trace = {}, {}
    for k,r in rows.items():
        a = sources[r["source"]]
        answer = normalize(r["answer"])
        passages = evidence(a,r)
        log = {}
        for stage in ("original","variants"):
            log[stage] = {s:assess(answer,v.get("text"),passages,v,answers)
                          for s,v in r[stage].items()}
        current = log["variants"]
        if set(current) != {"direct","indirect"}:
            raise ValueError("Missing generation outcome")
        if all(v["status"]=="pass" for v in current.values()):
            left,right = [tokens(r["variants"][s]["text"]) for s in ("direct","indirect")]
            if left==right or len(left & right)/len(left | right) >= .85:
                # A direct-only repair must never evict the untouched indirect clue.
                discard = "direct" if set(r["original"])=={"direct"} else "indirect"
                current[discard]["status"] = "reject"
                current[discard]["reasons"].append("repeated_wording")
        chosen = {s:r["variants"][s]["text"] for s,v in current.items() if v["status"]=="pass"}
        if recover and not chosen and all(v["status"]=="reject" for v in current.values()):
            mask = fallback(a,answer,index,answers)
            log["fallback"] = mask
            if mask["status"]=="pass":
                chosen["direct"] = mask["clue"]
        log["answer"] = answer
        log["origin"] = "mask" if chosen and "fallback" in log else "generated" if chosen else "missing"
        choices[k],trace[k] = chosen,log
    return dict(choices=choices, trace=trace, topics=topics)


def finish_reviewed(rows, corpus, options, api=None):
    """Finalize reviewed rows. An optional existing client permits one bounded repair pass."""
    from .repair41 import generate, review
    rows = deepcopy(rows)
    before = screen_grid(rows,corpus,recover=False)
    tasks = {}
    remaining = 3 - sum(bool(r["original"]) for r in rows.values())
    for k in sorted(rows, key=lambda k:(len(before["choices"][k]), k)):
        if len(tasks)>=remaining:
            break
        row = rows[k]
        if row["original"] or api is None:
            continue
        decisions = before["trace"][k]["variants"]
        failed = [s for s,v in decisions.items() if v["status"]=="reject"]
        if not failed or any(v["status"]=="unavailable" for v in decisions.values()):
            continue
        option = options[k]
        if (option.story, option.answer, option.evidence) != (row["source"],row["answer"],row["evidence"]):
            raise ValueError("Repair source changed")
        feedback = {s:dict(text=row["variants"][s].get("text"), reasons=decisions[s]["reasons"],
                           support=row["variants"][s].get("support"),
                           exclusion=row["variants"][s].get("exclusion")) for s in failed}
        tasks[k] = (option, failed, dict(preserve=before["choices"][k], failures=feedback))
    if tasks:
        generate(api, tasks, rows, repair=True)
        review(api, options, rows, defer_pair_check=True)
    return dict(rows=rows, repairs=list(tasks), **screen_grid(rows,corpus))


def build(options, rows, corpus, api):
    """Existing structured generator and reviewer, with safeguards before and after repair."""
    from .repair41 import generate, review
    from .normalization import STYLES
    if set(options)!=set(rows) or any(r["variants"] or r["original"] for r in rows.values()):
        raise ValueError("Expected a new layout without prior attempts")
    rows = deepcopy(rows)
    sources = {str(a.source.url):a for a in corpus}
    keys = list(options)
    if len(keys)!=8 or len({r["source"] for r in rows.values()})!=8:
        raise ValueError("Expected eight qualifying sources")
    for k, option in options.items():
        if (sources.get(option.story)!=option.article or option.answer!=rows[k]["answer"]
                or list(option.evidence)!=rows[k]["evidence"]):
            raise ValueError("Option does not match source evidence")
        evidence(option.article,rows[k])
    for i in range(0,len(keys),4):
        generate(api,{k:(options[k],STYLES,None) for k in keys[i:i+4]},rows)
    review(api,options,rows,defer_pair_check=True)
    return finish_reviewed(rows,corpus,options,api)
