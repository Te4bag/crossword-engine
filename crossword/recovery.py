"""A rejected story may have one evidence-backed repair before expanding the pool."""
import json

from .development import creator_messages, observe
from .news import distinct
from .storage import fingerprint, save


def repair_messages(article, review):
    messages = creator_messages(article, numbered=False)
    messages[0]["content"] += """
This is the only repair request for this story. Review the rejection reasons. Replace
the weak pairs. You may reuse an answer with better clues or choose a better answer.
Both clues must independently identify the same single word from this specific news.
Use a different concrete reported fact for each clue. No outside facts, definitions,
name meanings, or references to text order. If part of a name, specify which part.
Keep each clue concise and self-contained. Copy a short EXACT body span as evidence.
Output exactly three candidates in the required JSON structure, no other fields."""
    data = json.loads(messages[1]["content"])
    data["prior_pairs_and_reasons"] = review["pairs"]
    data["prior_validation_errors"] = review["contract_rejections"]
    messages[1]["content"] = json.dumps(data, ensure_ascii=False)
    return messages


def recover_article(article, original, review_fn, directory, *, live=False):
    """Use the same reviewer twice at most. Never retry an inference failure."""
    selected, review = review_fn(article, original, "original")
    history = [dict(review, stage="original")]
    if selected:
        return selected, history
    key = fingerprint(str(article.source.url))[:16]
    repaired = observe("creator", repair_messages(article, review),
                       directory / "repairs" / f"{key}.json", live=live, article=article)
    selected, second = review_fn(article, repaired, "repair")
    history.append(dict(second, stage="repair"))
    return selected, history


def recover_pool(articles, generate, review_fn, expand, sufficient, directory, *, live=False):
    """One finite expansion of the same day, only if the original pool falls short.

    The caller provides the date's eligible archive slice, budgeted generation and
    quality reviewer. Both stages use that same reviewer, never player outcomes.
    """
    day = articles[0].source.published_date
    pack, pool, history = [], [], []
    for stage in ("initial", "expanded"):
        batch = articles if stage == "initial" else expand(day)
        if any(a.source.published_date != day for a in batch):
            raise ValueError("Cannot expand a pool using a different day")
        for article in distinct(pack + list(batch))[len(pack):]:
            entries, reviews = recover_article(article, generate(article), review_fn,
                                               directory, live=live)
            pack.append(article)
            pool.extend(entries)
            history.extend(reviews)
            save(directory / "pool.json", history)
            if stage == "expanded" and sufficient(pool):
                return pool, pack
        if sufficient(pool):
            return pool, pack
    raise ValueError("Insufficient eligible stories after same-day expansion")
