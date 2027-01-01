"""Creator-side features and small pooled, prior-centred logistic models (D33–D35)."""
import math
import re

from .contracts import reading_pack

MODELS = ("availability", "d07")
TOKEN_VERSION = 1
STOP_WORDS = frozenset(
    "a an and are as at be by for from had has have he her his in is it of on or she "
    "that the their this to was were what when where which who whose will with".split()
)


def prior(model="availability"):
    """A zero intercept means even odds for an indirect blank with no reading signal."""
    if model == "availability":
        access = {"available": math.log(2)}
    elif model == "d07":
        access = {"in_topic": math.log(2) / 2, "headline_visible": math.log(2) / 2}
    else:
        raise ValueError("Unknown model")
    return dict(intercept=0.0, **access, direct=math.log(1.25), fraction=math.log(2))


def access(word, articles, persona):
    """Whole answer anywhere in the actual reading, including unrelated stories."""
    pack = reading_pack(articles, persona, "permitted")
    term = re.compile(r"\b" + re.escape(word.answer) + r"\b", re.I)
    headline = any(term.search(r.headline) for r in pack)
    body = any(term.search(r.body or "") for r in pack)
    return dict(available=headline or body, headline_visible=headline,
                in_topic=persona == word.topic + "_fan")


def features(word, articles, persona, style, clue, fraction, evidence):
    """Use the same supporting passages for either variant, even when only one is played.

    The source headline is visible. Passage overlap is missing if no supporting body
    excerpt is visible. Creator-only overlap excludes tokens found anywhere in the pack.
    No lexical feature participates in the two production regressions.
    """
    if style not in ("direct", "indirect") or not 0 <= fraction <= 1:
        raise ValueError("Invalid style or revealed fraction")
    article = next((a for a in articles if a.source == word.source), None)
    if article is None or article.topic != word.topic:
        raise ValueError("Entry source absent or topic mismatch")
    passages = [evidence] if isinstance(evidence, str) else list(evidence or ())
    if any(not p.strip() or p not in article.body for p in passages):
        raise ValueError("Evidence must be an exact passage from the associated source")
    pack = reading_pack(articles, persona, "permitted")
    reading = [s for r in pack for s in (r.headline, r.body) if s]
    visible = [p for p in passages if any(p in s for s in reading)]
    hidden = [p for p in passages if p not in visible]

    def tokens(text):
        terms = set(re.findall(r"[a-z]+|[0-9]+(?:\.[0-9]+)?", text.casefold()))
        return terms - STOP_WORDS - {word.answer.casefold()}

    terms = tokens(clue)
    title = tokens(article.source.title)
    body = tokens(" ".join(visible))
    private = tokens(" ".join(hidden)) - tokens(" ".join(reading))

    def overlap(context):
        return len(terms & context) / len(terms) if terms and context else None

    return dict(**access(word, articles, persona), direct=style == "direct", fraction=fraction,
                headline_overlap=overlap(title), passage_overlap=overlap(body),
                visible_overlap=overlap(title | body), creator_only_overlap=overlap(private),
                evidence_accessible=bool(passages) and not hidden)


def _vector(names, row):
    values = [1.0 if k == "intercept" else float(row[k]) for k in names]
    if any(not 0 <= x <= 1 for x in values):
        raise ValueError("Features must be finite and in [0,1]")
    return values


def _response(row):
    if type(row["correct"]) is not bool:
        raise ValueError("Only scored attempts enter model fitting or evaluation")
    return int(row["correct"])


def _sigmoid(z):
    t = math.exp(-abs(z))
    return 1 / (1 + t) if z >= 0 else t / (1 + t)


def predict(weights, row):
    return _sigmoid(math.sumprod(weights.values(), _vector(weights, row)))


def _deviance(z, y):
    # Stable binary cross entropy including very confident mistakes.
    return max(z, 0) - y * z + math.log1p(math.exp(-abs(z)))


def losses(weights, rows):
    if not rows:
        raise ValueError("No scored attempts")
    brier = entropy = 0.0
    for row in rows:
        z = math.sumprod(weights.values(), _vector(weights, row))
        y = _response(row)
        brier += (_sigmoid(z) - y) ** 2
        entropy += _deviance(z, y)
    return dict(brier=brier / len(rows), log_loss=entropy / len(rows))


def _solve(matrix, rhs):
    """Gaussian elimination for the small positive definite penalized Hessian."""
    n = len(rhs)
    for i in range(n):
        pivot = matrix[i][i]
        for j in range(i + 1, n):
            scale = matrix[j][i] / pivot
            for k in range(i + 1, n):
                matrix[j][k] -= scale * matrix[i][k]
            rhs[j] -= scale * rhs[i]
    for i in reversed(range(n)):
        rhs[i] = (rhs[i] - math.sumprod(matrix[i][i+1:], rhs[i+1:])) / matrix[i][i]
    return rhs


def fit(rows, center, strength=1.0):
    """Refit on cumulative attempts with summed loss + λ/2 ||weights − center||².

    λ=1 means unit prior standard deviation for every log-odds coefficient, including
    the intercept. Fixed total prior weight allows the data to dominate as they accrue.
    """
    if not math.isfinite(strength) or strength <= 0:
        raise ValueError("Regularization strength must be positive and finite")
    if not any(center.keys() == prior(model).keys() for model in MODELS):
        raise ValueError("Expect the availability or D07 predictors")
    if not all(math.isfinite(v) for v in center.values()):
        raise ValueError("Prior must be finite")
    data = [(_vector(center, row), _response(row)) for row in rows]
    initial = list(center.values())
    n = len(initial)

    def objective(w):
        penalty = strength * sum((a - b) ** 2 for a, b in zip(w, initial)) / 2
        return penalty + sum(_deviance(math.sumprod(w, x), y) for x, y in data)

    w = initial[:]
    for _ in range(60):
        grad = [strength * (v - b) for v, b in zip(w, initial)]
        hess = [[strength if i == j else 0.0 for i in range(n)] for j in range(n)]
        for x, y in data:
            p = _sigmoid(math.sumprod(w, x))
            for i in range(n):
                grad[i] += (p - y) * x[i]
                for j in range(n):
                    hess[i][j] += p * (1 - p) * x[i] * x[j]
        if max(map(abs, grad)) < 1e-8:
            return dict(zip(center, w))
        step = _solve(hess, grad)
        current, rate = objective(w), 1.0
        while rate > 1e-10:
            candidate = [v - rate * d for v, d in zip(w, step)]
            if objective(candidate) <= current + 1e-12:
                w = candidate
                break
            rate /= 2
        else:
            break
    raise ArithmeticError("Penalized logistic fit did not converge")
