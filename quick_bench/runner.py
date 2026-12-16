"""Run fixed cases with independent repetitions and keep every raw response."""
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
import time
from typing import Any, Callable

from .client import Target, chat, discover_model
from .tasks import TASK_NAMES, make_case, prompt, verify


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def summarize(rows: list[dict[str, Any]], tasks: list[str], repeat: int, fast: bool) -> dict:
    scores = {}
    for task in tasks:
        selected = [row for row in rows if row["task"] == task]
        verified = [row["verification"] for row in selected if row.get("verification")]
        scores[task] = {
            "attempted": len(selected),
            "evaluated": len(verified),
            "passed": sum(bool(v.get("passed")) for v in verified) if task != "multilingual_cycle" else None,
            "format_passed": sum(bool(v.get("format_pass")) for v in verified) if task == "multilingual_cycle" else None,
            "errors": sum(bool(row.get("error")) for row in selected),
        }
    usage = [row.get("usage") for row in rows]
    tokens = sum(u.get("total_tokens", 0) for u in usage if isinstance(u, dict) and isinstance(u.get("total_tokens"), int))
    costs = [u.get("cost") for u in usage if isinstance(u, dict)]
    exact_tasks = [task for task in tasks if task != "multilingual_cycle"]
    return {
        "profile": "fast" if fast else "full", "repeat": repeat,
        "calls": len(rows), "reported_tokens": tokens,
        "calls_without_usage": sum(not isinstance(u, dict) or not isinstance(u.get("total_tokens"), int) for u in usage),
        "reported_cost_usd": sum(value for value in costs if type(value) in (int, float)),
        "calls_without_cost": len(rows) - sum(type(value) in (int, float) for value in costs),
        "exact_passed": sum(scores[task]["passed"] for task in exact_tasks),
        "exact_attempted": sum(scores[task]["attempted"] for task in exact_tasks),
        "tasks": scores,
    }


def run_target(target: Target, tasks: list[str], fast: bool, repeat: int,
               progress: Callable[[str], None] | None = None,
               checkpoint: Callable[[dict[str, Any]], None] | None = None,
               previous: dict[str, Any] | None = None) -> dict[str, Any]:
    started = _utc_now()
    tick = time.monotonic()
    model = discover_model(target)
    public = {"name": model if target.name == "model" else target.name,
              "base_url": target.base_url, "model": model,
              "max_tokens": target.max_tokens, "timeout": target.timeout,
              "concurrency": target.concurrency, "request_options": target.request_options}
    rows = [row for row in (previous or {}).get("cases", []) if not row.get("error")]
    completed = {(row["task"], row["case_id"], row["repetition"]) for row in rows}
    status = "complete"

    def snapshot(state: str) -> dict[str, Any]:
        ordered = sorted(rows, key=lambda row: (tasks.index(row["task"]),
                                                row["repetition"], row["case_id"]))
        return {"target": public, "status": state, "started_at": started,
                "finished_at": _utc_now() if state != "running" else None,
                "wall_seconds": time.monotonic() - tick,
                "summary": summarize(ordered, tasks, repeat, fast), "cases": ordered}

    def one(task: str, case_id: int, repetition: int) -> dict:
        case = make_case(task, case_id)
        instruction = prompt(task, case)
        for attempt in range(4):
            result = chat(target, model, instruction)
            if result.get("error") not in ("http_429", "empty_content") or attempt == 3:
                break
            delay = (max(result.get("retry_after_seconds") or 0, 10 * (2 ** attempt))
                     if result.get("error") == "http_429" else 2 ** attempt)
            time.sleep(delay)
        verification = verify(task, case, result["response"]) if not result["error"] else None
        return {"task": task, "case_id": case_id, "repetition": repetition,
                "case": case, "prompt": instruction, **result, "verification": verification}

    for task in tasks:
        if progress:
            progress(f"{target.name}: {task} ({repeat if fast else 12 * repeat} calls)")
        jobs = [(task, case_id, rep) for rep in range(repeat)
                for case_id in range(1 if fast else 12)
                if (task, case_id, rep) not in completed]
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
