"""One alternative initial prompt per development story with zero originally approved pairs."""
import argparse
import json
import time
from collections import Counter

from . import development, reviewer
from .intervention import OUT, RUN, load, reviewed_groups, write_table
from .qualification import capacity, previous_usage, review_batches, usage
from .storage import fingerprint, save

EXTRA = """
Before writing each pair, locate TWO different identifying facts in this article.
Choose a different answer if you cannot ground both. Make the direct clue name the
event and its strongest distinguishing detail. Use another reported fact as the
indirect route. Test each clue against competing entities in this story. A category
with several members is insufficient. Avoid definitions, etymology, list positions,
outside trivia, broad generalizations and unreported relationships. Preserve modality,
roles, amounts and units. Explicitly ask for the part of a name you want. Prefer
one concrete everyday news noun where both facts are available. Check the answer
does not occur even across words in either clue. Return exactly three objects with
the required four keys. Do not include your checks."""


def targets():
    return [a for a, g in reviewed_groups()
            if g["stage"] == "original" and not any(p["accepted"] for p in g["pairs"])]


def run(live=False):
    articles = targets()
    if len(articles) != 4:
        raise ValueError("Unexpected target count")
    prior = previous_usage() + [dict(total_tokens=8000)]
    prior.extend(load(p) for p in (RUN / "strict").glob("*.json"))
    prior.extend(load(p) for p in (RUN / "evidence").glob("*.json"))
    if len(prior) != 29:
        raise ValueError("Complete the reviewer calibration first")
    capacity(prior, 4 + 2, 8000)
    directory = RUN / "generation"
    groups, ledger, rejected = [], [], []
    for i, a in enumerate(articles, 1):
        path = directory / f"create-{i}.json"
        messages = development.creator_messages(a, numbered=False)
        messages[0]["content"] += EXTRA
        if live and not path.exists() and ledger:
            time.sleep(12)
        record = development.observe("creator", messages, path, live=live, article=a)
        if record["error"]:
            raise RuntimeError(f"Generation stopped at {i}: {record['error']}")
        ledger.append(usage(path, record))
        print("Story", i, "valid", len(record["accepted"]), "rejected", record["rejected"],
              "tokens", record["total_tokens"], flush=True)
        groups.append((a, record["accepted"]))
        invalid = [p for p in json.loads(record["raw_content"])["candidates"]
                   if p not in record["accepted"]]
        rejected.append(dict(source=str(a.source.url), errors=record["rejected"],
                             rejected_objects=invalid, prompt_hash=fingerprint(messages)))
    if len(reviewer.batches(groups)) > 2:
        raise ValueError("Review budget exceeded")
    pairs = {(str(a.source.url), p["answer"]): p for a, ps in groups for p in ps}
    save(OUT / "generation_contract.json", rejected)
    try:
        rows = review_batches(groups, directory, "audit", live, ledger, evidence=True)
    except ValueError as error:
        # Never consume partial coverage. Preserve the structurally valid objects for audit.
        if str(error) != "Invalid verdict fields":
            raise
        attempted = {str(a.source.url) for batch in reviewer.batches(groups)[:len(ledger)-4]
                     for a, ps in batch}
        rows = [dict(source=source, **pair, status="unavailable" if source in attempted else "unrequested")
                for (source, _), pair in pairs.items()]
        write_table("generation.csv", rows)
        write_table("generation_usage.csv", ledger)
        print("FAIL automated review:", error, "No scores or retries.")
        if live:
            raise
        return
    for row in rows:
        row.update(pairs[row["source"], row["answer"]])
    write_table("generation_usage.csv", ledger)
    if rows:
        write_table("generation.csv", rows)
    print("Reviewer decisions", Counter(r["decision"] for r in rows))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true")
    run(parser.parse_args().live)
