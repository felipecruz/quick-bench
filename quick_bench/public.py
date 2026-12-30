"""Generate a public snapshot. Never serialize raw run metadata or free text."""
import json
from pathlib import Path

from .identity import NAMES, identity
from .tasks import TASK_NAMES

PUBLIC_NAMES = {**NAMES, "s5-nano": "S5 Nano", "pascal-mini-base": "Pascal Mini Base"}
QUANTS = {"unknown", "Q4_K_M", "Q8_0", "FP16", "BF16", "FP32", "UNQUANTIZED", "INT8", "INT4"}


def public_data(results):
    best = {}
    for run in results:
        model, deployment, quant = identity(run.get("target") or {})
        if model not in PUBLIC_NAMES or deployment not in {"local", "remote"} or quant not in QUANTS:
            continue
        key = (PUBLIC_NAMES[model], deployment, quant)
        for task, score in ((run.get("summary") or {}).get("tasks") or {}).items():
            if task not in TASK_NAMES or task == "multilingual_cycle":
                continue
            passed, total, errors = (score.get(k) for k in ("passed", "attempted", "errors"))
            if not all(type(v) is int for v in (passed, total, errors)):
                continue
            if not (0 <= passed <= total - errors <= total and 0 < total <= 2400):
                continue
            priority = (total, -errors, run.get("status") == "complete")
            previous = best.get((key, task))
            if previous and previous[0] > priority:
                continue
            best[key, task] = priority, [passed, total, errors]
    tasks = [t for t in TASK_NAMES if any(task == t for _, task in best)]
    models = []
    for key in sorted({key for key, _ in best}):
        name, deployment, quant = key
        scores = [best[key, task][1] if (key, task) in best else None for task in tasks]
        models.append(dict(name=name, deployment=deployment, quant=quant, scores=scores))
    return dict(tasks=tasks, models=models)


def publish(results):
    data = public_data(results)
    if not data["models"]:
        raise ValueError("No approved public scores found")
    folder = Path("docs")
    folder.mkdir(exist_ok=True)
    target = folder / "index.html"
    template = Path(__file__).with_name("public.html").read_text()
    payload = json.dumps(data, separators=(",", ":")).replace("<", "\\u003c")
    target.write_text(template.replace("PUBLIC_SCORES", payload))
    print(f"Generated {target} with {len(data['models'])} models and {len(data['tasks'])} tasks")
