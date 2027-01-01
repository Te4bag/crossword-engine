"""Offline qualification metrics. Reference decisions never participate in live selection."""
import json
import re
from collections import Counter

import check_puzzle
from . import facts, grid
from .audit4 import SEEDS, reviewed_groups
from .budget import OUT, RUN, charge, ledger, load
from .contracts import Candidate
from .build4 import MAX_NODES, url
from .news import DEV_DAY, replay
from .qualification_report import defect


def totals(rows):
    return dict(calls=len(rows), budgeted_tokens=sum(map(charge, rows)),
        **{k: round(sum(r.get(k) or 0 for r in rows), 3) for k in (
        "prompt_tokens", "completion_tokens", "reasoning_tokens", "total_tokens", "seconds")},
        missing_bills=sum(r.get("total_tokens") is None for r in rows))


def legacy():
    rows = load(OUT / "history.json")
    lookup = {(r["review_id"], r["answer"]): r for r in rows}
    contracts, missing = [], 0
    proposals, repairs = [], []
    for article, group in reviewed_groups():
        for item in group["contract_rejections"]:
            if item["original"] is None:
                missing += 1
            else:
                try:
                    Candidate(article=article, **item["original"])
                except ValueError as exc:
                    contracts.append(exc.errors(include_input=False)[0]["msg"])
                else:
                    raise AssertionError("Expected structural exclusion")
        for p in group["pairs"]:
            c = Candidate(article=article, **{k: p[k] for k in ("answer", "direct", "indirect", "evidence")})
            # The archive lacks proposed types for rejected entries. Approximate with source casing.
            kind = "common" if re.search(r"\b" + c.answer.lower() + r"\b", article.body) else "name"
            entry = grid.Entry(c, kind)
            row = lookup[group["review_id"], c.answer]
            (proposals if group["stage"] == "original" else repairs).append((entry, row))
    decisions = {id(e): r for e, r in proposals + repairs}
    viable, seen, history, selected = [e for e, _ in proposals], set(), [], []
    used_repairs = set()
    while True:
        try:
            layout = grid.arrange(viable, SEEDS[0], max_nodes=MAX_NODES)
        except grid.SearchLimit:
            history.append("search_limit")
            break
        except ValueError:
            sources = {e.story for e in viable} | used_repairs
            eligible = [e for e, r in repairs if e.story not in sources]
            if not eligible or len(used_repairs) == 3:
                history.append("no_grid")
                break
            story = eligible[0].story
            used_repairs.add(story)
            viable.extend(e for e in eligible if e.story == story)
            continue
        pending = [p.entry for p in layout if id(p.entry) not in seen]
        if not pending:
            selected = [dict(answer=p.entry.answer, status=decisions[id(p.entry)]["status"])
                        for p in layout]
            break
        batch = pending[:3]
        history.append([e.answer for e in batch])
        seen.update(map(id, batch))
        blocked = {id(e) for e in batch if decisions[id(e)].get("verdict") != "pass"}
        viable = [e for e in viable if id(e) not in blocked]
    return dict(outcomes=Counter(r["status"] for r in rows),
                by_defect=Counter(defect(dict(answer=r["answer"], stage=r["stage"],
                    expected_accept=str(r["expected"]))) for r in rows if r["status"] == "false_accept"),
                raw_missing=missing, replayed_exclusions=contracts, selected=selected,
                selective_lookups=len(seen), selective_trace=history, repairs_used=len(used_repairs))


def verify_grid(build, articles):
    """Check each variant via the supplied validator, with in-memory empty play fixtures only."""
    if not build["selected"]:
        return False
    by_key = {r["key"]: r for r in build["candidates"] if "key" in r}
    rows = [by_key[w["key"]] for w in build["selected"]]
    assert all(r["status"] == "approved" for r in rows)
    assert len({r["source"] for r in rows}) == 8
    assert {r["kind"] for r in rows} == {"name", "common"}
    assert all(sum(r["topic"] == t for r in rows) >= 2 for t in grid.TOPICS)
    for style in ("direct", "indirect"):
        words = [dict(id=w["word"], answer=w["answer"], direction="down" if w["down"] else "across",
                      row=w["row"], col=w["col"], topic=r["topic"], clue=r[style],
                      source=articles[r["source"]].source.model_dump(mode="json"))
                 for w, r in zip(build["selected"], rows, strict=True)]
        errors = check_puzzle.check(dict(puzzle_id="geometry-check", news_date=DEV_DAY.isoformat(),
            grid=build["grid"], words=words, plays=[dict(persona=p, attempts=[], gave_up=False,
                words_solved=0) for p in check_puzzle.LIMIT]))
        if errors:
            raise ValueError(errors)
    return True


def fresh(name, articles, labels):
    build = load(OUT / (name + ".json"))
    rows = build["candidates"]
    valid = [r for r in rows if "key" in r]
    passed = [r for r in valid if r["status"] == "approved"]
    reviewed = [r for r in valid if r["status"] in {"approved", "semantic"}]
    safe = [r for r in valid if labels[r["key"]]["decision"] == "pass"]
    comparison = Counter(("true_" if (r in safe) == (r in passed) else "false_")
                         + ("accept" if r in passed else "reject") for r in reviewed)
    chosen = {p["key"] for p in build["selected"]}
    # Diagnostic only. Never put a normalized object back into a locked pool.
    recovered = []
    for r in rows:
        if r.get("reason") == "invalid answer" and re.fullmatch("[A-Za-z]{3,9}", r["answer"]):
            try:
                facts.certify(articles[r["source"]], dict(r, answer=r["answer"].upper()))
            except ValueError:
                continue
            recovered.append(r)
    def coverage(items):
        return dict(pairs=len(items), sources=len({r["source"] for r in items}),
                    by_topic=Counter(
                        dict((r["source"], r["topic"]) for r in items).values()))
    pool = [grid.Entry(Candidate(article=articles[r["source"]], answer=r["answer"],
                      evidence=articles[r["source"]].body, direct=r["direct"], indirect=r["indirect"]),
                      r["kind"]) for r in safe]
    try:
        grid.arrange(pool, build["seed"], max_nodes=MAX_NODES)
        feasible = "yes"
    except grid.SearchLimit:
        feasible = "search_limit"
    except ValueError:
        feasible = "no"
    return dict(status=build["status"], reason=build["reason"], generated=coverage(rows),
                structurally_valid=coverage(valid), reviewed=coverage(reviewed),
                approved=coverage(passed), source_audit_pass=coverage(safe), source_audit_grid=feasible,
                exclusions=Counter(r["reason"] for r in rows if "key" not in r),
                case_only_recoverable=coverage(recovered),
                case_only_added_sources=len({r["source"] for r in recovered} - {r["source"] for r in valid}),
                audit_codes=Counter(labels[r["key"]]["decision"] for r in valid),
                review_skipped=len(valid)-sum("review" in r for r in valid),
                operational_events=[e for e in build["events"] if e["status"] not in
                                    ("provisional", "examined", "abstain")],
                counts=Counter(r["status"] for r in rows), comparison=comparison,
                unreviewed_valid=sum(r in safe and r["status"]=="unreviewed" for r in valid),
                repaired=len(build["repaired"]), expansion=build["expanded"],
                provisional_grids=sum(e["status"]=="provisional" for e in build["events"]),
                selected_audit_pass=sum(r["key"] in chosen for r in safe),
                legal_grid=verify_grid(build, articles))


def main():
    articles = replay()
    if (RUN / "expansion.json").exists():
        articles += replay(RUN / "expansion.json")
    sources = {url(a): a for a in articles}
    labels = load(OUT / "source_audit.json")
    assert set(labels) == set(load(RUN / "blind.json"))
    usage = ledger()
    report = {"history": legacy()}
    for name in ("build1", "build2"):
        report[name] = fresh(name, sources, labels)
    for name in list(report):
        calls = [r for r in usage if r["phase"] == name]
        report[name]["cost"] = totals(calls)
        report[name]["review_cost"] = totals([r for r in calls if r["kind"] == "review"])
    hist = report["history"]["outcomes"]
    report["qualified"] = (hist["true_accept"] >= 8 and hist["false_accept"] == 0
        and report["history"]["cost"]["calls"] <= 10
        and report["history"]["cost"]["budgeted_tokens"] <= 40000
        and sum(hist[k] for k in ("true_accept","false_reject","true_reject","false_accept")) == 37
        and all(report[b]["legal_grid"] and report[b]["selected_audit_pass"] == 8
                and report[b]["cost"]["calls"] <= 16 and report[b]["cost"]["budgeted_tokens"] <= 32000
                for b in ("build1", "build2")))
    output = json.dumps(report, indent=2)
    (OUT / "summary.json").write_text(output + "\n", encoding="utf-8")
    print(output)


if __name__ == "__main__":
    main()
