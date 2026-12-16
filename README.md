# Quick Bench

Small text tasks with checkable answers. Quick Bench sends prompts to an OpenAI-compatible endpoint, saves each response as it arrives, and builds a static HTML report. The suite currently has 19 exact-answer tasks and one multilingual format task. See [copyable prompts and reference answers](TASKS.md).

## Run

Requires Python 3.10+ and [uv](https://docs.astral.sh/uv/).

```sh
uv sync --locked
export OPENROUTER_API_KEY='your-key'
uv run python -m quick_bench run \
  --base-url https://openrouter.ai/api/v1 \
  --model deepseek/deepseek-v4.1-flash-1214 \
  --key-env OPENROUTER_API_KEY \
  --output results/deepseek.json
```

The default is 12 cases per task (240 calls); `--fast` runs one case per task (20 calls). Use `--tasks queue_transform,ledger_updates` to select tasks. For multiple models, copy [models.example.json](models.example.json) to `models.local.json`, edit it, and run:

```sh
uv run python -m quick_bench matrix --config models.local.json --output results/matrix.json
uv run python -m quick_bench consolidate
open results/benchmark.html
```

The HTML page ranks models, compares any two task by task, and shows prompts, responses, and checks. `results/`, local configs, and keys are excluded from Git. Run `uv run python -m unittest discover -s tests -q` for local checks.

## Manual experiments

These scores come from saved runs in `results/benchmark.json` on this workstation. Each task group contains six tasks with 12 cases each. The first group covers rules, state, scheduling, repair, counterexamples, and information gathering; the second covers corrections, precedence, feasibility, routes, and a string machine.

| Model | First group | Second group |
|---|---:|---:|
| DeepSeek V4.1 Flash | 72/72 | 72/72 |
| GPT-6.3 Astra | 72/72 | 72/72 |
| Gemini Neon | 72/72 | 72/72 |
| Kimi Pro | 72/72 | 72/72 |
| Qwen4 Max | 72/72 | 72/72 |
| Inkling 2 Mini | 71/72 | 70/72 |
| Qwen4 35B A3B | 69/72 | 70/72 |
| Pixtral Large | 23/72 | 21/72 |

The [first](configs/openrouter-eight-new-tasks-2026-12-14.json) and [second](configs/openrouter-eight-six-challenges-2026-12-14.json) configs define those groups. We have **not run independent repeats** or tested enough prompt variants. These manual results show visible differences on these cases, but they are **not yet real-world research evidence** or a general capability ranking. We are still developing the suite.
