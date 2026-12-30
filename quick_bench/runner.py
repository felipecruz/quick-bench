"""Run fixed cases with independent repetitions and keep every raw response."""
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
import time
from typing import Any, Callable

from .workflows import LEVELS
from . import cognition, workflows
from .metrics import annotate, metrics, NOISE

SCALED = cognition.TASK_NAMES + workflows.TASK_NAMES
from .client import Target, chat, discover_target
from .tasks import TASK_NAMES, make_case, prompt, verify


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def summarize(rows: list[dict[str, Any]], tasks: list[str], repeat: int, fast: bool) -> dict:
    scores = {}
    for task in tasks:
        selected = [row for row in rows if row["task"] == task]
        verified = [row["verification"] for row in selected if row.get("verification")]
        scores[task] = {
            "metrics": metrics(selected, repeat, int(task in SCALED)),
            "attempted": len(selected),
            "evaluated": len(verified),
            "passed": sum(bool(v.get("passed")) for v in verified) if task != "multilingual_cycle" else None,
            "format_passed": sum(bool(v.get("format_pass")) for v in verified) if task == "multilingual_cycle" else None,
            "errors": sum(bool(row.get("error")) for row in selected),
        }
    difficulty = {}
    for level in LEVELS:
        group = [r for r in rows if r.get("case", {}).get("difficulty") == level]
        if group:
            evaluated = [r["verification"] for r in group if r.get("verification")]
            difficulty[level] = {
                "passed": sum(bool(v.get("passed")) for v in evaluated),
                "evaluated": len(evaluated),
                "errors": sum(bool(r.get("error")) for r in group),
            }
    usage = [row.get("usage") for row in rows]
    tokens = sum(u.get("total_tokens", 0) for u in usage if isinstance(u, dict) and isinstance(u.get("total_tokens"), int))
    costs = [u.get("cost") for u in usage if isinstance(u, dict)]
    exact_tasks = [task for task in tasks if task != "multilingual_cycle"]
    return {
        "metrics": metrics(rows, repeat, sum(t in SCALED for t in tasks)),
        "profile": "fast" if fast else "full", "repeat": repeat,
        "calls": len(rows), "reported_tokens": tokens,
        "calls_without_usage": sum(not isinstance(u, dict) or not isinstance(u.get("total_tokens"), int) for u in usage),
        "reported_cost_usd": sum(value for value in costs if type(value) in (int, float)),
        "calls_without_cost": len(rows) - sum(type(value) in (int, float) for value in costs),
        "exact_passed": sum(scores[task]["passed"] for task in exact_tasks),
        "exact_attempted": sum(scores[task]["attempted"] for task in exact_tasks),
        "tasks": scores, "difficulty": difficulty,
    }


def run_target(target: Target, tasks: list[str], fast: bool, repeat: int,
               progress: Callable[[str], None] | None = None,
               checkpoint: Callable[[dict[str, Any]], None] | None = None,
               previous: dict[str, Any] | None = None, seed=0, robustness=False) -> dict[str, Any]:
    started = _utc_now()
    tick = time.monotonic()
    target = discover_target(target)
    model = target.model
    public = target.public(model)
    if previous and previous.get("target") and previous.get("cases"):
        from .identity import identity
        if identity(previous["target"]) != identity(public):
            raise ValueError("Deployment or quantization changed since the checkpoint")
    rows = [row for row in (previous or {}).get("cases", []) if row.get("error") in (None, "output_truncated")]
    variants = ("baseline", "noise") if robustness else ("baseline",)
    completed = {(row["task"], row["case_id"], row["repetition"], row.get("variant", "baseline")) for row in rows}
    status = "complete"

    def snapshot(state: str) -> dict[str, Any]:
        ordered = sorted(rows, key=lambda row: (tasks.index(row["task"]),
                                                row["repetition"], row["case_id"], row.get("variant", "baseline")))
        return {"target": public, "status": state, "started_at": started,
                "finished_at": _utc_now() if state != "running" else None,
                "wall_seconds": time.monotonic() - tick,
                "summary": summarize(ordered, tasks, repeat, fast), "cases": ordered}

    def one(task: str, case_id: int, repetition: int, variant: str) -> dict:
        case = make_case(task, case_id, seed)
        instruction = (NOISE if variant == "noise" else "") + prompt(task, case)
        for attempt in range(4):
            result = chat(target, model, instruction)
            if result.get("error") not in ("http_429", "empty_content", "ConnectionResetError", "RemoteDisconnected") or attempt == 3:
                break
            delay = (max(result.get("retry_after_seconds") or 0, 10 * (2 ** attempt))
                     if result.get("error") == "http_429" else 2 ** attempt)
            time.sleep(delay)
        result["attempts"] = attempt + 1
        verification = verify(task, case, result["response"]) if not result["error"] else None
        if verification:
            annotate(task, case, result["response"], verification)
        return {"variant": variant, "task": task, "case_id": case_id, "repetition": repetition,
                "case": case, "prompt": instruction, **result, "verification": verification}

    for task in tasks:
        jobs = [(task, case_id, rep, variant) for rep in range(repeat)
                for case_id in range(1 if fast else 12)
                for variant in variants
                if (task, case_id, rep, variant) not in completed]
        if not jobs:
            continue
        if progress:
            progress(f"{target.name}: {task} ({len(jobs)} calls)")
        with ThreadPoolExecutor(max_workers=target.concurrency) as pool:
            futures = [pool.submit(one, *job) for job in jobs]
            for future in as_completed(futures):
                rows.append(future.result())
                if checkpoint:
                    checkpoint(snapshot("running"))
        if any(row["error"] and row["error"] != "output_truncated"
               for row in rows if row["task"] == task):
            status = "stopped_on_error"
            break
    result = snapshot(status)
    if checkpoint:
        checkpoint(result)
    return result
