"""CLI for one endpoint, repeated trials, and multi-model matrices."""
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import sys
import threading
import uuid

from .client import resolve_target
from .runner import run_target
from . import cognition, workflows
from .metrics import describe
from .tasks import DESCRIPTIONS, TASK_NAMES
from .site import render_page
from .identity import identity, metadata
from .simple import render_simple


def selected_tasks(value) -> list[str]:
    if value is None or value == "all":
        return list(TASK_NAMES)
    if value == "cognition":
        return list(cognition.TASK_NAMES)
    if value == "workflows":
        return list(workflows.TASK_NAMES)
    if value == "foundations":
        return [t for t in TASK_NAMES if t not in cognition.TASK_NAMES + workflows.TASK_NAMES]
    names = value.split(",") if isinstance(value, str) else value
    if not isinstance(names, list) or not names or any(name not in TASK_NAMES for name in names):
        raise ValueError(f"Choose tasks from: {', '.join(TASK_NAMES)}")
    if len(set(names)) != len(names):
        raise ValueError("Duplicate task")
    return names


def destination(value: str | None) -> Path:
    if value:
        return Path(value)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    return Path("results") / f"run-{stamp}-{uuid.uuid4().hex[:6]}.json"


def save(data: dict, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        with path.open("x") as output:
            output.write(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
    except FileExistsError as exc:
        raise ValueError(f"Output already exists: {path}") from exc


def consolidate(paths: list[Path]) -> dict:
    """Keep every source run and case; never silently average unlike protocols."""
    if not paths:
        raise ValueError("No run files found")
    runs = []
    results = []
    tasks = []
    hashes = set()
    for path in paths:
        data = json.loads(path.read_text())
        if data.get("schema_version") != 1 or not isinstance(data.get("results"), list):
            raise ValueError(f"Not a Quick Bench result: {path}")
        for task in data.get("tasks", []):
            if task not in tasks:
                tasks.append(task)
        if data.get("tasks_sha256"):
            hashes.add(data["tasks_sha256"])
        runs.append({"source": str(path), "status": data.get("status", "unknown"),
                     "seed": data.get("seed"), "robustness": data.get("robustness"),
                     "fast": data.get("fast"), "repeat": data.get("repeat"),
                     "tasks_sha256": data.get("tasks_sha256"),
                     "target_count": len(data["results"])})
        for item in data["results"]:
            copied = dict(item)
            target = item.get("target") or {}
            copied["target"] = {**target, **metadata(target)}
            copied["source_run"] = str(path)
            results.append(copied)
    return {"schema_version": 1, "benchmark_version": "0.1.0",
            "kind": "consolidated", "status": "complete",
            "sources": runs, "protocol_hashes": sorted(hashes),
            "mixed_protocols": len(hashes) > 1, "tasks": tasks,
            "expected_calls": sum(len(item.get("cases", [])) for item in results),
            "completed_calls": sum(len(item.get("cases", [])) for item in results),
            "results": results}


def checkpoint(data: dict, path: Path) -> None:
    """Replace JSON and HTML snapshots after each completed call."""
    blob = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
    temp = path.with_name(path.name + ".tmp")
    temp.write_text(blob)
    os.replace(temp, path)
    page = path.with_suffix(".html")
    page_temp = page.with_name(page.name + ".tmp")
    page_temp.write_text(render_page(data))
    os.replace(page_temp, page)


def _status(passed: int | None, attempted: int, format_passed: int | None = None) -> str:
    if format_passed is not None:
        return f"{format_passed}/{attempted} format only"
    return f"{passed}/{attempted} exact"


def display(data: dict, path: Path | None = None) -> None:
    print("\nQUICK BENCH  ·  SIMPLE TEXT TASKS")
    print("─" * 76)
    print(f"Profile: {'fast' if data['fast'] else 'full'}  ·  Repeats: {data['repeat']}  ·  Targets: {len(data['results'])}")
    for result in data["results"]:
        target = result["target"]
        print(f"\n{target['name']}  ·  {target.get('model') or 'model discovery failed'}")
        print(f"  {target['base_url']}  ·  {result['status']}")
        if result.get("error"):
            print(f"  Error: {result['error']}")
            continue
        summary = result["summary"]
        for task, score in summary["tasks"].items():
            if not score["attempted"]:
                continue
            value = _status(score["passed"], score["attempted"], score["format_passed"])
            print(f"  {task.replace('_', ' ').title():<24} {value:<19} errors {score['errors']}")
        for level, counts in summary.get("difficulty", {}).items():
            print(f"  Difficulty · {level:<10} {counts['passed']}/{counts['evaluated']} evaluated"
                  f"  errors {counts['errors']}")
        print(f"  Exact tasks: {summary['exact_passed']}/{summary['exact_attempted']}  ·  "
              f"calls {summary['calls']}  ·  reported tokens {summary['reported_tokens']:,}  ·  "
              f"{result['wall_seconds']:.1f}s")
        if summary.get("metrics"):
            print("  " + describe(summary["metrics"]))
        if not summary["calls_without_cost"]:
            print(f"  Provider-reported cost: ${summary['reported_cost_usd']:.6f}")
        if summary["calls_without_usage"]:
            print(f"  Usage missing for {summary['calls_without_usage']} calls")
    if path:
        print(f"\nSaved JSON: {path}")
        print(f"Static page: {path.with_suffix('.html')}")
    if "multilingual_cycle" in data.get("tasks", []):
        print("Multilingual language order and meaning require human review.")


def matrix_config(path: Path) -> dict:
    data = json.loads(path.read_text())
    allowed = {"schema_version", "fast", "repeat", "tasks", "parallel_targets", "defaults", "targets"}
    if data.get("schema_version") != 1 or set(data) - allowed:
        raise ValueError("Expected schema_version=1 and supported matrix fields")
    if not isinstance(data.get("targets"), list) or not data["targets"]:
        raise ValueError("Matrix needs a nonempty targets list")
    if not isinstance(data.get("defaults", {}), dict):
        raise ValueError("defaults must be an object")
    if type(data.get("fast", False)) is not bool:
        raise ValueError("fast must be boolean")
    return data


def protocol_hash():
    digest = hashlib.sha256()
    for module in ("tasks.py", "hard_tasks.py", "workflows.py", "cognition.py", "metrics.py"):
        digest.update(Path(__file__).with_name(module).read_bytes())
    return digest.hexdigest()


def run_matrix(targets, tasks, fast, repeat, parallel_targets, progress,
               on_checkpoint=None, initial_results=None, resumed_from=None, seed=0, robustness=False):
    if type(repeat) is not int or not 1 <= repeat <= 100:
        raise ValueError("repeat must be 1..100")
    if type(parallel_targets) is not int or not 1 <= parallel_targets <= 16:
        raise ValueError("parallel_targets must be 1..16")
    results = initial_results or [{"target": target.public(),
                "status": "pending", "summary": None, "cases": []} for target in targets]
    digest = protocol_hash()
    lock = threading.Lock()
    def state(status="running"):
        return {"schema_version": 1, "benchmark_version": "0.1.0",
                "tasks_sha256": digest, "seed": seed, "robustness": robustness,
                "status": status, "fast": fast, "repeat": repeat, "tasks": tasks,
                "expected_calls": len(targets) * len(tasks) * (1 if fast else 12) * repeat * (2 if robustness else 1),
                "completed_calls": sum(len(item.get("cases", [])) for item in results),
                "results": results, "resumed_from": resumed_from}
    if on_checkpoint:
        on_checkpoint(state())
    def update(index, partial):
        with lock:
            results[index] = partial
            if on_checkpoint:
                on_checkpoint(state())
    def one(index, target):
        try:
            return run_target(target, tasks, fast, repeat, progress,
                              lambda partial: update(index, partial),
                              previous=results[index] if initial_results else None,
                              seed=seed, robustness=robustness)
        except Exception as exc:
            with lock:
                previous = dict(results[index])
            return {**previous, "status": "failed",
                    "error": f"{type(exc).__name__}: {exc}"}
    with ThreadPoolExecutor(max_workers=parallel_targets) as pool:
        futures = {pool.submit(one, i, target): i for i, target in enumerate(targets)}
        for future in as_completed(futures):
            update(futures[future], future.result())
    final = state("complete" if all(item["status"] == "complete" for item in results) else "partial")
    if on_checkpoint:
        on_checkpoint(final)
    return final


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="quick-bench", description="Run small text tasks on OpenAI-compatible endpoints")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("list", help="List tasks and what they test")
    one = sub.add_parser("run", help="Run one endpoint")
    one.add_argument("--base-url", required=True, help="API base ending in /v1")
    one.add_argument("--model", help="Auto-discovered when the endpoint exposes exactly one model")
    one.add_argument("--key", help="API key; prefer --key-env to keep it out of shell history")
    one.add_argument("--key-env", help="Environment variable containing the API key")
    one.add_argument("--deployment", choices=["local", "remote"])
    one.add_argument("--display-name")
    one.add_argument("--quantization", help="Recorded weight format, e.g. Q4_K_M or BF16")
    one.add_argument("--name", help="Label in the result")
    one.add_argument("--max-tokens", type=int, default=512)
    one.add_argument("--timeout", type=int, default=120)
    one.add_argument("--concurrency", type=int, default=2)
    one.add_argument("--reasoning-effort", choices=["low", "medium", "high"],
                     help="Optional OpenRouter reasoning effort")
    matrix = sub.add_parser("matrix", help="Run multiple models/endpoints from a JSON config")
    matrix.add_argument("--config", type=Path, required=True)
    matrix.add_argument("--parallel-targets", type=int)
    matrix.add_argument("--plan", action="store_true", help="Show call counts without credentials or API calls")
    matrix.add_argument("--resume-from", type=Path, help="Rerun missing or failed cases from a saved matrix")
    for cmd in (one, matrix):
        profile = cmd.add_mutually_exclusive_group()
        profile.add_argument("--fast", action="store_true", help="One case per task")
        profile.add_argument("--full", action="store_true", help="Twelve cases per task")
        cmd.add_argument("--repeat", type=int, help="Repeat the selected cases X times")
        cmd.add_argument("--seed", type=int, default=0, help="Cognition case seed")
        cmd.add_argument("--robustness", action="store_true", help="Pair every prompt with a distractor variant")
        cmd.add_argument("--tasks", help="Comma-separated names or all, foundations, workflows, cognition")
        cmd.add_argument("--output", help="JSON result path; defaults to a unique file in results/")
        cmd.add_argument("--json", action="store_true", help="Print only machine-readable JSON")
    report = sub.add_parser("report", help="Display a saved JSON result")
    report.add_argument("path", type=Path)
    site = sub.add_parser("site", help="Build a self-contained HTML page from saved JSON")
    site.add_argument("input", type=Path)
    site.add_argument("--output", type=Path)
    public = sub.add_parser("publish", help="Build a sanitized GitHub Pages snapshot locally")
    public.add_argument("inputs", nargs="*", type=Path, help="Run JSON files, default results/*.json")
    combined = sub.add_parser("consolidate", help="Combine saved runs into one JSON and static page")
    combined.add_argument("inputs", nargs="*", type=Path, help="Run JSON files; defaults to results/*.json")
    combined.add_argument("--output", type=Path, default=Path("results/benchmark.json"))
    args = parser.parse_args(argv)
    try:
        if args.command == "list":
            for name in TASK_NAMES:
                print(f"{name:<24} {DESCRIPTIONS[name]}")
            return 0
        if args.command == "report":
            display(json.loads(args.path.read_text()), args.path)
            return 0
        if args.command == "site":
            output = args.output or args.input.with_suffix(".html")
            output.parent.mkdir(parents=True, exist_ok=True)
            output.write_text(render_page(json.loads(args.input.read_text())))
            print(output)
            return 0
        if args.command == "publish":
            from .public import publish
            paths = args.inputs or sorted(p for p in Path("results").glob("*.json")
                                          if p.name != "benchmark.json" and not p.name.endswith(".local.json"))
            publish(consolidate(paths)["results"])
            return 0
        if args.command == "consolidate":
            output = args.output.resolve()
            inputs = args.inputs or sorted(Path("results").glob("*.json"))
            inputs = [path for path in inputs if path.resolve() != output and not path.name.endswith(".local.json")]
            data = consolidate(inputs)
            output.parent.mkdir(parents=True, exist_ok=True)
            checkpoint(data, output)
            simple = output.with_name(output.stem + "_simple.html")
            simple.write_text(render_simple(data, output.with_suffix(".html").name))
            print(f"Leaderboard: {simple}")
            print(f"Combined {len(data['sources'])} runs and {len(data['results'])} target results")
            print(f"Saved JSON: {output}\nStatic page: {output.with_suffix('.html')}")
            if data["mixed_protocols"]:
                print("Protocol hashes differ; compare source runs and cases before interpreting scores.")
            return 0
        if args.command == "run":
            target = resolve_target({"name": args.name or args.model or "model",
                                     "deployment": args.deployment, "display_name": args.display_name,
                                     "quantization": args.quantization, "base_url": args.base_url, "model": args.model,
                                     "api_key": args.key, "api_key_env": args.key_env,
                                     "max_tokens": args.max_tokens, "timeout": args.timeout,
                                     "concurrency": args.concurrency,
                                     "reasoning_effort": args.reasoning_effort})
            tasks, fast, repeat, parallel = selected_tasks(args.tasks), args.fast, (args.repeat if args.repeat is not None else 1), 1
            targets = [target]
        else:
            config = matrix_config(args.config)
            tasks = selected_tasks(args.tasks or config.get("tasks"))
            fast = False if args.full else args.fast or config.get("fast", False)
            repeat = args.repeat if args.repeat is not None else config.get("repeat", 1)
            parallel = args.parallel_targets or config.get("parallel_targets", 1)
            if args.plan:
                if type(repeat) is not int or not 1 <= repeat <= 100:
                    raise ValueError("repeat must be 1..100")
                planned = {"targets": [item.get("name") or item.get("model") for item in config["targets"]],
                           "tasks": tasks, "profile": "fast" if fast else "full", "repeat": repeat,
                           "calls_per_target": len(tasks) * (1 if fast else 12) * repeat * (2 if args.robustness else 1),
                           "total_calls": len(config["targets"]) * len(tasks) * (1 if fast else 12) * repeat * (2 if args.robustness else 1)}
                if args.json:
                    print(json.dumps(planned))
                else:
                    print(f"{planned['profile']} × {repeat}  ·  {len(tasks)} tasks  ·  {len(config['targets'])} targets")
                    print(f"{planned['calls_per_target']} calls per target; {planned['total_calls']} total calls; no network requests")
                    for name in planned["targets"]:
                        print(f"  {name}")
                return 0
            targets = [resolve_target(item, config.get("defaults")) for item in config["targets"]]
        initial_results = None
        resumed_from = None
        if args.command == "matrix" and args.resume_from:
            from .client import discover_target
            prior = json.loads(args.resume_from.read_text())
            targets = [discover_target(target) for target in targets]
            source_hash = protocol_hash()
            if (prior.get("tasks_sha256") != source_hash or prior.get("tasks") != tasks
                    or prior.get("seed", 0) != args.seed or prior.get("robustness", False) != args.robustness
                    or prior.get("fast") != fast or prior.get("repeat") != repeat
                    or len(prior.get("results", [])) != len(targets)
                    or any(identity(item["target"]) != identity(target.public())
                           for item, target in zip(prior["results"], targets))):
                raise ValueError("Resume source does not match the current tasks, profile, cases, models, deployments, or quantization")
            initial_results = prior["results"]
            resumed_from = str(args.resume_from)
        progress = None if args.json else lambda line: print(line, file=sys.stderr, flush=True)
        path = destination(args.output)
        if path.exists():
            raise ValueError(f"Output already exists: {path}")
        path.parent.mkdir(parents=True, exist_ok=True)
        try:
            result = run_matrix(targets, tasks, fast, repeat, parallel, progress,
                                lambda state: checkpoint(state, path), initial_results, resumed_from, args.seed, args.robustness)
        except KeyboardInterrupt:
            if path.exists():
                partial = json.loads(path.read_text())
                partial["status"] = "interrupted"
                checkpoint(partial, path)
            print(f"Interrupted; saved partial results in {path}", file=sys.stderr)
            return 130
        if args.json:
            print(json.dumps(result, ensure_ascii=False))
        else:
            display(result, path)
        return 0 if all(item["status"] == "complete" for item in result["results"]) else 1
    except (ValueError, OSError, json.JSONDecodeError) as exc:
        parser.error(str(exc))
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
