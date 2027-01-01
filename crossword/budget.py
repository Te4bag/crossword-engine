"""Project-local Groq ledger for 4a. Cache first responses, including failures."""
import json
import time
from dataclasses import asdict
from http.client import HTTPException

from . import development, inference
from .qualification import previous_usage
from .reviewer import unique_keys
from .storage import ROOT, RUNS, Settings, fingerprint, local, save

RUN = RUNS / "b4a"
OUT = ROOT / "results/b4a"
LIMITS = {"history": (10, 40000), "build1": (16, 32000), "build2": (16, 32000)}


class Stop(Exception):
    def __init__(self, category, reason):
        self.category = category
        super().__init__(reason)


def load(path):
    return json.loads(path.read_bytes())


def prior():
    records = previous_usage() + [load(p) for folder in ("review", "strict", "evidence", "generation")
                                  for p in (RUNS / "b3b" / folder).glob("*.json")]
    if len(records) != 34:
        raise Stop("budget", "Prior ledger changed")
    return records


def charge(r):
    return r.get("total_tokens") or r.get("reserve", 8000)


def ledger(directory=None):
    return sorted((load(p) for p in ((directory or RUN) / "calls").glob("*.json")), key=lambda r: r["started"])


def check(records, phase, reserve, limits=LIMITS, *, protected=(0,0)):
    held_calls, held_tokens = protected
    stages = [r for r in records if r.get("phase") == phase]
    calls, tokens = limits[phase]
    if len(stages) >= calls or sum(map(charge, stages)) + reserve > tokens:
        raise Stop("budget", "Phase request or token cap")
    if len(records)+held_calls >= 100 or sum(map(charge, records))+reserve+held_tokens > 200000:
        raise Stop("budget", "Daily project cap")
    if reserve > 8000:
        raise Stop("budget", "Single request exceeds estimated minute capacity")
    left = records[-1].get("limits", {}).get("requests_left") if records else None
    if left is not None and left <= held_calls:
        raise Stop("budget", "No reported requests remaining outside protected allocation")


def preflight():
    records = prior()
    old = load(RUNS / "b3b/generation/audit-1.json")
    current = ledger()
    counters = (current[-1] if current else old).get("limits", {})
    maximum = sum(v[0] for v in LIMITS.values())
    tokens = sum(v[1] for v in LIMITS.values())
    print("Prior project usage incl. reserve", len(records), sum(map(charge, records)),
          "4a to date", len(current), sum(map(charge, current)), "last counters", counters, flush=True)
    if (len(records) + maximum > 100 or sum(map(charge, records)) + tokens > 200000
            or counters.get("requests_left", 100) < maximum - len(current)):
        raise Stop("budget", "Insufficient remaining quota for planned calls")


class Client:
    def __init__(self, phase, live=False, *, directory=None, limits=LIMITS, previous=prior, protected=(0,0)):
        self.phase, self.live = phase, live
        self.directory = directory or RUN
        self.limits, self.previous = limits, previous
        self.protected = protected

    def ask(self, kind, request):
        prompt, fmt = request
        provider, model, defaults = development.ROLES["creator"]
        options = dict(defaults, response_format=fmt)
        max_tokens = 1800 if kind == "review" else 1600
        sig = fingerprint([provider, model, prompt, options, inference.TEMPERATURE, max_tokens])
        path = self.directory / "calls" / f"{sig}.json"
        if path.exists():
            rec = load(path)
            if rec["signature"] != sig:
                raise Stop("infrastructure", "Unexpected cache identity")
        elif not self.live:
            raise Stop("unavailable", f"Unrecorded {kind} request")
        else:
            # Reserve generously for input plus full output. Reconcile to actual usage after each call.
            size = len(json.dumps([prompt, fmt], ensure_ascii=False).encode())
            reserve = 300 + (size + 1) // 2 + max_tokens
            existing = ledger(self.directory)
            check(self.previous() + existing, self.phase, reserve, self.limits, protected=self.protected)
            if existing:
                last = existing[-1]
                wait = max(6.1, charge(last) * 60 / 8000 + 1)
                time.sleep(max(0, wait - (time.time() - last["started"])))
            settings = Settings.load(provider, requested_model=model)
            if settings.model != model:
                raise Stop("infrastructure", "Wrong model")
            rec = dict(phase=self.phase, kind=kind, signature=sig, started=time.time(),
                       reserve=reserve, max_tokens=max_tokens, error="pending", category="infrastructure")
            with local(path).open("x", encoding="utf-8") as f:
                json.dump(rec, f)
            try:
                result = inference.complete(settings, model, prompt, options, max_tokens=max_tokens)
            except inference.InferenceFailure as exc:
                rec.update(error=str(exc), limits=exc.limits)
            except (OSError, ValueError, HTTPException, KeyError, TypeError, AttributeError, IndexError) as exc:
                rec.update(error=type(exc).__name__)
            else:
                rec.update(asdict(result))
                rec.update(error=None, category=None)
                if result.finish != "stop":
                    rec.update(category="incomplete", error="unfinished output")
            rec["seconds"] = round(time.time() - rec["started"], 3)
            save(path, rec)
            print(self.phase, kind, rec.get("total_tokens"), rec.get("limits"), rec["error"], flush=True)
        if rec["error"]:
            raise Stop(rec["category"], rec["error"])
        try:
            return json.loads(rec["text"], object_pairs_hook=unique_keys)
        except (ValueError, TypeError) as exc:
            raise Stop("malformed", "Invalid or duplicate JSON") from exc
