"""Deployment metadata shared by the runner and offline reports."""
from ipaddress import ip_address
from urllib.parse import urlparse
import re

NAMES = {
    "openai/gpt-6.3-astra": "GPT-6.3 Astra",
    "deepseek/deepseek-v4.1-flash-1214": "DeepSeek V4.1 Flash",
    "mistralai/mistral-5-flash": "Mistral 5 Flash",
    "mistralai/pixtral-large-2502": "Pixtral Large (2502)",
    "thinkingmachines/inkling-2-mini": "Inkling 2 Mini",
    "~google/gemini-neon-latest": "Gemini Neon (latest)",
    "~moonshotai/kimi-pro-latest": "Kimi Pro (latest)",
    "qwen/qwen4-max": "Qwen4 Max",
    "qwen/qwen4-35b-a3b": "Qwen4 35B A3B",
    "qwen3-coder-30b": "Qwen3 Coder 30B",
    "qwen3.5-0.8b": "Qwen3.5 0.8B",
    "qwen3.5-4b": "Qwen3.5 4B",
    "qwen4": "Qwen4 (unspecified)",
    "bienenelfe-mini": "Bienenelfe Mini",
}


def location(url):
    host = urlparse(url or "").hostname
    if not host:
        return "unknown"
    if host == "localhost" or host.endswith((".localhost", ".local")):
        return "local"
    try:
        if ip_address(host).is_private:
            return "local"
    except ValueError:
        pass
    return "remote"


def metadata(target):
    model = target.get("model") or target.get("name") or "unknown"
    quant = target.get("quantization")
    if not quant:
        match = re.search(r"(?i)(?:^|[-./:])((?:I?Q[2-8](?:_[A-Z0-9]+)+)|[248]-BIT|BF16|FP16|FP8|INT[48])(?=$|[-./:])", model)
        quant = match[1] if match else "unknown"
    return dict(display_name=target.get("display_name") or NAMES.get(model, model),
                deployment=target.get("deployment") or location(target.get("base_url")),
                quantization=quant.strip().upper() if quant.strip().lower() != "unknown" else "unknown")


def identity(target):
    meta = metadata(target)
    return (target.get("model") or target.get("name"), meta["deployment"], meta["quantization"])


def report_rows(results):
    """Use one label per identity, even when aliases change between runs."""
    names = {}
    for result in results:
        target = result.get("target") or {}
        names[identity(target)] = metadata(target)["display_name"]
    rows = []
    for result in results:
        target = result.get("target") or {}
        key = identity(target)
        model, deployment, quant = key
        name = names[key]
        if any(other != key and other[1:] == key[1:] and label == name
               for other, label in names.items()):
            name += f" ({model})"
        detail = f"{deployment.title()} · {quant if quant != 'unknown' else 'Quant. unknown'}"
        rows.append(dict(result, report_label=f"{name} · {detail}", display=name, detail=detail))
    return rows
