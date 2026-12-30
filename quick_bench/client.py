"""Small OpenAI-compatible chat client. Credentials never enter saved results."""
from dataclasses import dataclass, field, replace
import json
import os
import re
import time
from typing import Any
from urllib import error, request
from urllib.parse import urlparse


@dataclass(frozen=True)
class Target:
    name: str
    base_url: str
    model: str | None
    api_key: str
    max_tokens: int = 512
    timeout: int = 120
    concurrency: int = 2
    request_options: dict[str, Any] = field(default_factory=dict)
    deployment: str | None = None
    quantization: str | None = None
    display_name: str | None = None

    quantization_source: str | None = None

    def public(self, model=None):
        from .identity import metadata
        info = vars(self).copy()
        del info["api_key"]
        if model:
            info["model"] = model
            if self.name == "model":
                info["name"] = model
        return {**info, **metadata(info)}


def resolve_target(item: dict[str, Any], defaults: dict[str, Any] | None = None) -> Target:
    merged = {**(defaults or {}), **item}
    allowed = {"deployment", "display_name", "quantization", "name", "base_url", "model", "api_key", "api_key_env",
               "max_tokens", "timeout", "concurrency", "request_options", "reasoning_effort"}
    if set(merged) - allowed:
        raise ValueError(f"Unknown target fields: {sorted(set(merged) - allowed)}")
    url = str(merged.get("base_url", "")).rstrip("/")
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.hostname or parsed.username or parsed.password or parsed.query or parsed.fragment:
        raise ValueError("base_url must be an HTTP(S) URL")
    if bool(merged.get("api_key")) == bool(merged.get("api_key_env")):
        raise ValueError("Provide exactly one of api_key or api_key_env")
    key = merged.get("api_key") or os.environ.get(str(merged.get("api_key_env")))
    if not key:
        raise ValueError(f"Missing credential for {merged.get('name', url)}")
    model = merged.get("model")
    if model is not None and (not isinstance(model, str) or not model):
        raise ValueError("model must be a nonempty string")
    limits = {}
    for field, low, high, default in (("max_tokens", 1, 32768, 512),
                                       ("timeout", 1, 3600, 120),
                                       ("concurrency", 1, 32, 2)):
        value = merged.get(field, default)
        if type(value) is not int or not low <= value <= high:
            raise ValueError(f"{field} must be {low}..{high}")
        limits[field] = value
    name = str(merged.get("name") or model or "model")
    options = merged.get("request_options", {})
    if not isinstance(options, dict) or set(options) & {"model", "messages", "stream", "api_key"}:
        raise ValueError("request_options must be an object without model, messages, stream or api_key")
    options = dict(options)
    effort = merged.get("reasoning_effort")
    if effort is not None:
        if effort not in ("low", "medium", "high") or "reasoning" in options:
            raise ValueError("reasoning_effort must be low, medium or high and cannot duplicate reasoning")
        options["reasoning"] = {"effort": effort}
    labels = {k: merged.get(k) for k in ("display_name", "deployment", "quantization")}
    for k, v in labels.items():
        if v is not None and (not isinstance(v, str) or not v.strip()):
            raise ValueError(f"{k} must be a nonempty string")
    if labels["deployment"] not in (None, "local", "remote"):
        raise ValueError("deployment must be local or remote")
    return Target(name, url, model, key, **limits, request_options=options, **labels)


def _get_json(url: str, key: str, timeout: int) -> dict:
    req = request.Request(url, headers={"Authorization": f"Bearer {key}"})
    with request.urlopen(req, timeout=timeout) as response:
        return json.load(response)


def discover_target(target: Target) -> Target:
    """Read metadata once per local target, even with an explicit model ID."""
    local = target.public()["deployment"] == "local"
    if target.model and (not local or target.quantization):
        return target
    try:
        data = _get_json(target.base_url + "/models", target.api_key,
                         min(5, target.timeout) if target.model else target.timeout)
    except (OSError, ValueError):
        if target.model:
            return target
        raise
    entries = data.get("data") if isinstance(data, dict) else None
    models = [m for m in entries if isinstance(m, dict) and isinstance(m.get("id"), str)
              and m["id"]] if isinstance(entries, list) else []
    if not target.model:
        if len(models) != 1:
            preview = ", ".join(m["id"] for m in models[:5]) or "none"
            raise ValueError(f"Endpoint exposes {len(models)} models ({preview}); pass --model or set model in config")
        target = replace(target, model=models[0]["id"])
    matches = [m for m in models if m["id"] == target.model]
    if local and not target.quantization and len(matches) == 1:
        entry = matches[0]
        quant = entry.get("quantization") or entry.get("quant")
        if isinstance(quant, str) and re.fullmatch(r"[a-zA-Z0-9._-]{1,48}", quant):
            source = "launch" if entry.get("quantization_source") == "launch" else "endpoint"
            return replace(target, quantization=quant, quantization_source=source)
    return target


def discover_model(target: Target) -> str:
    return discover_target(target).model


def chat(target: Target, model: str, prompt: str) -> dict[str, Any]:
    payload = {"model": model, "messages": [
        {"role": "system", "content": "Follow the user's output format exactly. Return only the final answer."},
        {"role": "user", "content": prompt}], "max_tokens": target.max_tokens,
        **target.request_options}
    req = request.Request(target.base_url + "/chat/completions",
                          data=json.dumps(payload).encode(),
                          headers={"Authorization": f"Bearer {target.api_key}",
                                   "Content-Type": "application/json"})
    start = time.monotonic()
    try:
        with request.urlopen(req, timeout=target.timeout) as response:
            data = json.load(response)
        choice = data["choices"][0]
        message = choice["message"]
        content = message.get("content")
        if not isinstance(content, str) or not content.strip():
            return {"error": "output_truncated" if choice.get("finish_reason") == "length" else "empty_content",
                    "response": "", "usage": data.get("usage"),
                    "finish_reason": choice.get("finish_reason"), "served_model": data.get("model"),
                    "latency_seconds": time.monotonic() - start}
        return {"error": "output_truncated" if choice.get("finish_reason") == "length" else None,
                "response": content, "usage": data.get("usage"),
                "finish_reason": choice.get("finish_reason"), "served_model": data.get("model"),
                "latency_seconds": time.monotonic() - start}
    except error.HTTPError as exc:
        retry_header = exc.headers.get("Retry-After") if exc.headers else None
        try:
            retry_after = max(0, min(120, int(retry_header))) if retry_header else None
        except ValueError:
            retry_after = None
        return {"error": f"http_{exc.code}", "response": "", "usage": None,
                "retry_after_seconds": retry_after,
                "latency_seconds": time.monotonic() - start}
    except (error.URLError, TimeoutError, OSError, ValueError, KeyError, IndexError, TypeError) as exc:
        if isinstance(exc, error.URLError) and isinstance(exc.reason, ConnectionResetError):
            exc = exc.reason
        return {"error": type(exc).__name__, "response": "", "usage": None,
                "latency_seconds": time.monotonic() - start}
