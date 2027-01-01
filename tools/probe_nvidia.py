"""Time a single direct NVIDIA SSE Hello call without the SDK or project transport."""
import argparse
import http.client
import json
import os
import socket
import ssl
import time
from datetime import datetime, timezone
from pathlib import Path

from dotenv import dotenv_values

ROOT = Path(__file__).resolve().parents[1]
HOST = "integrate.api.nvidia.com"
MINIMAX = "minimaxai/minimax-m3.1-flash"
CONTROL = "nvidia/nemotron-3.5-bolt-e4b"


def probe(model, key):
    text = 'Reply with only "Hello"'
    if model == MINIMAX:
        message = [{"type": "text", "text": text}]
        options = dict(max_tokens=16384, seed=0)
        limit = 240
    else:
        message = text
        options = dict(max_tokens=1024, seed=42, parallel_tool_calls=True,
                       chat_template_kwargs={"enable_thinking": True})
        limit = 90
    body = json.dumps(dict(model=model, messages=[{"role": "user", "content": message}],
                           stream=True, temperature=1, top_p=.95, **options)).encode()
    headers = {"Accept": "text/event-stream", "Content-Type": "application/json",
               "Authorization": "Bearer " + key}
    info = dict(model=model, utc=datetime.now(timezone.utc).isoformat(), limit_s=limit,
                headers_s=None, first_event_s=None, first_token_s=None, first_answer_s=None,
                completed_s=None, http=None, match=False)
    ctx = ssl.create_default_context()
    start = time.monotonic()

    def now():
        return round(time.monotonic() - start, 4)

    def remaining():
        left = limit - (time.monotonic() - start)
        if left <= 0:
            raise TimeoutError
        return left

    stage = "dns"
    conn = http.client.HTTPSConnection(HOST, context=ctx)
    try:
        addresses = socket.getaddrinfo(HOST, 443, type=socket.SOCK_STREAM)
        info["dns_s"] = now()
        stage = "tcp"
        for family, kind, proto, _, address in addresses:
            raw = socket.socket(family, kind, proto)
            try:
                raw.settimeout(remaining())
                raw.connect(address)
                break
            except OSError:
                raw.close()
        else:
            raise ConnectionError
        info["tcp_s"] = round(now() - info["dns_s"], 4)
        stage = "tls"
        tls_start = now()
        raw.settimeout(remaining())
        conn.sock = sock = ctx.wrap_socket(raw, server_hostname=HOST)
        info.update(tls_s=round(now()-tls_start, 4), connected_s=now(), tls=sock.version(),
                    family=family.name)
        stage = "send"
        sock.settimeout(remaining())
        conn.request("POST", "/v1/chat/completions", body, headers)
        info["sent_s"] = now()
        print("Request sent", info, flush=True)
        stage = "headers"
        sock.settimeout(remaining())
        response = conn.getresponse()
        info.update(headers_s=now(), http=response.status)
        info["response"] = {k: response.getheader(k) for k in
                            ("content-type", "date", "retry-after", "server", "transfer-encoding")
                            if response.getheader(k)}
        print("Response headers", info["http"], info["headers_s"], info["response"], flush=True)
        if response.status != 200:
            info["error"] = "HTTP failure"
            return info
        stage = "stream"
        answer = []
        while True:
            sock.settimeout(remaining())
            line = response.readline(1024 * 1024)
            if not line:
                if info.get("finish"):
                    info["completed_s"] = now()
                else:
                    info["error"] = "incomplete stream"
                break
            if not line.startswith(b"data:"):
                continue
            payload = line[5:].strip()
            if payload == b"[DONE]":
                info["completed_s"] = now()
                break
            data = json.loads(payload)
            if info["first_event_s"] is None:
                info["first_event_s"] = now()
            if data.get("error"):
                info["error"] = "stream error"
                break
            for choice in data.get("choices", []):
                delta = choice.get("delta") or {}
                content = delta.get("content")
                if info["first_token_s"] is None and (content or delta.get("reasoning_content")
                                                      or delta.get("reasoning")):
                    info["first_token_s"] = now()
                if content:
                    if info["first_answer_s"] is None:
                        info["first_answer_s"] = now()
                    answer.append(content)
                if choice.get("finish_reason"):
                    info["finish"] = choice["finish_reason"]
        info["match"] = "".join(answer).strip() == "Hello" and info["completed_s"] is not None
    except (OSError, http.client.HTTPException, ValueError) as exc:
        info.update(error=type(exc).__name__, stage=stage)
    finally:
        conn.close()
        info["elapsed_s"] = now()
    return info


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", choices=[MINIMAX, CONTROL])
    args = parser.parse_args()
    config = {**dotenv_values(ROOT / ".env"), **os.environ}
    if config.get("LLM_BASE_URL", "").rstrip("/") != "https://" + HOST + "/v1":
        raise SystemExit("Expected NVIDIA configuration")
    result = probe(args.model, config["LLM_API_KEY"])
    print("PASS" if result["match"] else "FAIL", json.dumps(result))
    directory = ROOT / "runs"
    directory.mkdir(exist_ok=True)
    with (directory / "nvidia-probes.jsonl").open("a", encoding="utf-8") as out:
        out.write(json.dumps(result) + "\n")
    raise SystemExit(0 if result["match"] else 1)
