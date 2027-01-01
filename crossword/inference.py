"""Single-request interface for chat-completion providers. No automatic failover."""
import json
import math
from dataclasses import dataclass, field
from http.client import HTTPSConnection
from urllib.parse import urlsplit

from .storage import Settings

TIMEOUT = 90
TEMPERATURE = 0
MAX_TOKENS = 1024
NVIDIA_OPTIONS = {
    "qwen/qwen4-35b-a3b": {"chat_template_kwargs": {"enable_thinking": False}},
    "google/gemma-3-12b-it": {},
    "minimaxai/minimax-m3.1-flash": {"reasoning_effort": "low"},
}


@dataclass(frozen=True)
class Completion:
    text: str | None
    finish: str
    prompt_tokens: int | None = None
    completion_tokens: int | None = None
    limits: dict = field(default_factory=dict)
    total_tokens: int | None = None
    reasoning_tokens: int | None = None
    cached_tokens: int | None = None
    neurons: float | None = None
    reasoning_present: bool = False


class InferenceFailure(Exception):
    """Safe error code only. Never include headers, prompts or provider response bodies."""

    def __init__(self, code, limits=None):
        super().__init__(code)
        self.limits = limits or {}


def quota_headers(headers):
    """Only retain numerical quota counters. No response or request identifiers."""
    allowed = {"x-ratelimit-limit-requests": "rpd", "x-ratelimit-limit-tokens": "tpm",
               "x-ratelimit-remaining-requests": "requests_left",
               "x-ratelimit-remaining-tokens": "tokens_left", "retry-after": "retry_seconds"}
    return {field: int(headers[name]) for name, field in allowed.items()
            if str(headers.get(name, "")).isdigit()}


def completion_from_response(data, headers, limits):
    """Keep reported usage, including invisible output. Never retain reasoning text."""
    choice = data["choices"][0]
    message = choice["message"]
    usage = data.get("usage") or {}
    details = usage.get("completion_tokens_details") or {}
    inputs = usage.get("prompt_tokens_details") or {}
    neurons = usage.get("neurons")
    if neurons is None:
        neurons = headers.get("cf-ai-neurons")
    if neurons is not None:
        try:
            neurons = float(neurons)
            if not math.isfinite(neurons) or neurons < 0:
                neurons = None
        except (TypeError, ValueError):
            neurons = None
    return Completion(
        text=message.get("content"), finish=choice["finish_reason"],
        prompt_tokens=usage.get("prompt_tokens"), completion_tokens=usage.get("completion_tokens"),
        limits=limits, total_tokens=usage.get("total_tokens"),
        reasoning_tokens=details.get("reasoning_tokens", usage.get("reasoning_tokens")),
        cached_tokens=inputs.get("cached_tokens"), neurons=neurons,
        reasoning_present=bool(message.get("reasoning") or message.get("reasoning_content")),
    )


def complete(settings: Settings, model: str, messages: list[dict], options: dict, *,
             max_tokens=MAX_TOKENS) -> Completion:
    """Normalize the common chat API. Provider options and credentials stay outside gameplay."""
    url = urlsplit(settings.base_url)
    if url.scheme != "https" or not url.hostname:
        raise ValueError("Expected an HTTPS provider")
    body = dict(options, model=model, messages=messages, temperature=TEMPERATURE, max_tokens=max_tokens)
    headers = {"Content-Type": "application/json", "Accept": "application/json",
               "Authorization": "Bearer " + settings.api_key.get_secret_value()}
    conn = HTTPSConnection(url.hostname, url.port, timeout=TIMEOUT)
    try:
        conn.request("POST", url.path.rstrip("/") + "/chat/completions",
                     json.dumps(body).encode(), headers)
        response = conn.getresponse()
        response_headers = getattr(response, "headers", {})
        limits = quota_headers(response_headers)
        if response.status != 200:
            raise InferenceFailure(f"HTTP_{response.status}", limits)
        data = json.load(response)
    finally:
        conn.close()
    return completion_from_response(data, response_headers, limits)
