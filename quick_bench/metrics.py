"""Diagnostic scores for exact-answer tasks. Undefined ratios are null."""

import json
from collections import Counter, defaultdict

from .tasks import _json_response, verify
from .workflows import LEVELS

NOISE = "Unrelated metadata (ignore): archive shelf 17, label violet.\n"


def annotate(task, case, text, verdict):
    if task == "multilingual_cycle":
        return
    valid = verdict["status"] != "invalid_format"
    verdict["format_pass"] = valid
    verdict["semantic_pass"] = verdict["passed"] if valid else None
    try:
        obj = _json_response(text)
    except (ValueError, TypeError):
        return
    if not valid:
        expected = verdict["expected"]
        if (
            not isinstance(expected, dict)
            or len(expected) != 1
            or isinstance(obj, dict)
        ):
            return
        key = "calls" if task == "queue_transform" else next(iter(expected))
        obj = {key: obj}
        recovered = verify(task, case, json.dumps(obj))
        if recovered["status"] == "invalid_format":
            return
        verdict["semantic_pass"] = recovered["passed"]
    verdict["normalized"] = json.dumps(obj, sort_keys=True, separators=(",", ":"))


def ratio(x, y):
    return x / y if y else None


def metrics(rows, repeat, scaled_tasks):
    rows = [r for r in rows if r["task"] != "multilingual_cycle"]
    completed = [r for r in rows if r.get("verification")]
    checks = [r["verification"] for r in completed]
    passed = sum(bool(v.get("passed")) for v in checks)
    semantic = [
        v["semantic_pass"] for v in checks if v.get("semantic_pass") is not None
    ]
    answers = defaultdict(Counter)
    paired = defaultdict(dict)
    levels = defaultdict(list)
    for r in rows:
        v = r.get("verification") or {}
        key = (r["task"], r.get("case_id"))
        variant = r.get("variant", "baseline")
        if "normalized" in v:
            answers[key, variant][v["normalized"]] += 1
        paired[key, r.get("repetition", 0)][variant] = bool(v.get("passed"))
        if variant == "baseline":
            levels[r.get("case", {}).get("difficulty")].append(bool(v.get("passed")))

    def pairs(n):
        return n * (n - 1) // 2

    comparisons = sum(pairs(sum(c.values())) for c in answers.values())
    matches = sum(pairs(n) for c in answers.values() for n in c.values())
    trials = [p["noise"] for p in paired.values() if p.get("baseline") and "noise" in p]
    tolerance = None
    if scaled_tasks and all(
        len(levels[l]) == 3 * repeat * scaled_tasks for l in LEVELS
    ):
        tolerance = "below_easy"
        for l in LEVELS:
            if sum(levels[l]) / len(levels[l]) < 0.8:
                break
            tolerance = l

    def efficiency(key, scale=1):
        values = [
            r.get(key) if key == "latency_seconds" else (r.get("usage") or {}).get(key)
            for r in rows
        ]
        if all(type(x) in (float, int) and x >= 0 for x in values):
            return ratio(passed * scale, sum(values))
        return None

    return {
        "strict_accuracy": ratio(passed, len(rows)),
        "semantic_accuracy": ratio(sum(semantic), len(semantic)),
        "semantic_evaluated": len(semantic),
        "unresolved": len(checks) - len(semantic),
        "format_compliance": ratio(
            sum(bool(v.get("format_pass")) for v in checks), len(checks)
        ),
        "completion_rate": ratio(len(completed), len(rows)),
        "consistency": ratio(matches, comparisons),
        "consistency_pairs": comparisons,
        "robustness": ratio(sum(trials), len(trials)),
        "robustness_pairs": len(trials),
        "complexity_tolerance": tolerance,
        "correct_per_1k_tokens": efficiency("total_tokens", 1000),
        "correct_per_usd": efficiency("cost"),
        "correct_per_second": efficiency("latency_seconds"),
    }


def describe(scores):
    parts = []
    for name in (
        "strict_accuracy",
        "semantic_accuracy",
        "format_compliance",
        "completion_rate",
        "consistency",
        "robustness",
        "complexity_tolerance",
        "correct_per_1k_tokens",
        "correct_per_usd",
        "correct_per_second",
    ):
        value = scores.get(name)
        if value is None:
            continue
        label = name.replace("_", " ")
        display = (
            value
            if isinstance(value, str)
            else (f"{value:.3g}" if name.startswith("correct") else f"{value:.1%}")
        )
        parts.append(f"{label} {display}")
    if scores.get("unresolved"):
        parts.append(f"unresolved {scores['unresolved']}")
    return " · ".join(parts)
