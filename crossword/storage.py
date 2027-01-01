"""Project-local JSON artifacts. Never serialize credentials or headers."""
import hashlib
import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path

from dotenv import dotenv_values
from pydantic import BaseModel, SecretStr

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / ".cache"
RUNS = ROOT / "runs"
VALIDATOR_SHA256 = "f58904bcb1d9f8ab0527a071b03c24d5f310ffdf72af5cc2318b51d5abd18d1b"


class Settings(BaseModel):
    api_key: SecretStr
    model: str
    base_url: str

    @classmethod
    def load(cls, provider="nvidia", *, requested_model=None):
        config = {**dotenv_values(ROOT / ".env"), **os.environ}
        if provider != "nvidia":
            if not re.fullmatch(r"[a-z][a-z0-9_]*", provider):
                raise ValueError("Unknown provider")
            prefix = provider.upper()
            base = config.get(prefix + "_BASE_URL") or ""
            key = config.get(prefix + "_API_KEY") or ""
            model = config.get(prefix + "_MODEL") or requested_model
            if provider == "groq":
                base = "https://api.groq.com/openai/v1"
            if provider == "cloudflare":
                account = config.get("CLOUDFLARE_ACCOUNT_ID") or ""
                if not re.fullmatch("[a-fA-F0-9]{32}", account):
                    raise ValueError("Missing or invalid Cloudflare account ID")
                base = f"https://api.cloudflare.com/client/v4/accounts/{account}/ai/v1"
            if not (base and key and model):
                raise ValueError("Unknown provider or incomplete provider-specific settings")
            if key == config.get("LLM_API_KEY") or key.startswith("nvapi-"):
                raise ValueError("Refusing to reuse the NVIDIA key")
            return cls(api_key=key, model=model, base_url=base.rstrip("/"))
        if not all(config.get(k) for k in ("LLM_API_KEY", "LLM_MODEL", "LLM_BASE_URL")):
            raise ValueError("Missing NVIDIA settings in .env or environment")
        url = config["LLM_BASE_URL"].rstrip("/")
        if url != "https://integrate.api.nvidia.com/v1":
            raise ValueError("Unexpected NVIDIA endpoint")
        return cls(api_key=config["LLM_API_KEY"], model=config["LLM_MODEL"], base_url=url)


def encoded(data) -> bytes:
    return json.dumps(data, sort_keys=True, ensure_ascii=False, allow_nan=False).encode("utf-8")


def fingerprint(data) -> str:
    return hashlib.sha256(encoded(data)).hexdigest()


def local(path: Path) -> Path:
    path = path.resolve()
    if not path.is_relative_to(ROOT):
        raise ValueError("Artifacts must stay inside the project")
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def save(path: Path, data) -> None:
    target = local(path)
    temp = target.with_suffix(target.suffix + ".tmp")
    temp.write_bytes(encoded(data))
    temp.replace(target)


def event(path: Path, name: str, **values) -> None:
    record = dict(event=name, utc=datetime.now(timezone.utc).isoformat(), **values)
    with local(path).open("ab") as out:
        out.write(encoded(record) + b"\n")
