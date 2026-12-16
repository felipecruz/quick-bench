# Quick Bench

A small, standalone benchmark for **one-answer text tasks**. Give it an OpenAI-compatible API endpoint and key; it sends prompts, checks answers, and saves every prompt, response, verdict, latency, and reported token count and provider-reported cost when available. Python 3.10+ and [uv](https://docs.astral.sh/uv/) are the only requirements.

## Run one model

```sh
uv sync --locked
export OPENROUTER_API_KEY='your-key'
uv run python -m quick_bench run \
  --base-url https://openrouter.ai/api/v1 \
  --model deepseek/deepseek-v4.1-flash-1214 \
  --key-env OPENROUTER_API_KEY \
  --reasoning-effort low --max-tokens 2048 \
  --fast
```

OpenRouter uses `POST /api/v1/chat/completions` with Bearer authentication and a model ID; see its [API documentation](https://openrouter.ai/docs/api/api-reference/chat/send-chat-completion-request). For a local endpoint exposing exactly one model, omit `--model`; Quick Bench discovers it with `GET /models`. An endpoint with multiple models needs `--model`.

`--fast` runs the first case of each of the twenty tasks (**20 calls**). Without it, Quick Bench runs all 12 cases per task (**240 calls**). `--repeat 5` repeats the selected case set five times: 100 calls with `--fast`, or 1,200 calls with the full set. Repetitions measure response stability on the **same cases**, not accuracy on new cases. Use `--tasks queue_transform,ledger_updates` to select tasks.

The CLI prints a readable table and saves a JSON result **after every completed call**. It also writes a self-contained HTML page beside the JSON. Set `--output path.json` for a specific file, `--json` for machine-readable stdout, or `uv run python -m quick_bench report path.json` to reopen a saved result. `uv run python -m quick_bench list` lists all tasks.

## Run a model matrix

Copy [models.example.json](models.example.json) to `models.local.json` and edit its targets. Each target can have its own endpoint, model, key environment variable (or `api_key` in a private file), token limit, timeout, concurrency, and optional `reasoning_effort` or `request_options`.

```sh
uv run python -m quick_bench matrix --config models.local.json --output results/matrix.json
uv run python -m quick_bench matrix --config models.local.json --repeat 3 --json > results/matrix-stdout.json
```

The config can set `fast`, `repeat`, `tasks`, and `parallel_targets`. CLI options override those values. Targets run in parallel only when `parallel_targets` is greater than one; requests within a target use its `concurrency` setting. A transport failure stops later tasks for that target and remains visible in JSON. Keys are never copied into results. `models.local.json` and `results/` are ignored by Git.

If a run stops on a transient API error, resume it into a new result file. Successful cases are reused; failed and missing cases are retried. The original file remains available for audit.

```sh
uv run python -m quick_bench matrix --config models.local.json --full \
  --resume-from results/matrix.json --output results/matrix-resumed.json
```

See [copy-and-paste task examples](TASKS.md) for all twenty prompts and reference answers.

## Consolidated benchmark

Combine all saved run files into one benchmark and static page:

```sh
uv run python -m quick_bench consolidate
open results/benchmark.html
```

The command reads `results/*.json`, excludes its own output, and writes `results/benchmark.json` and `results/benchmark.html`. Pass specific files to include a curated set: `uv run python -m quick_bench consolidate results/run-a.json results/run-b.json --output results/comparison.json`. Every model row links back to its source run, and all prompts, responses, checks, token counts, and known costs remain available. Different task-source hashes are flagged rather than silently treated as a like-for-like comparison. Regenerate a page from any saved JSON with `uv run python -m quick_bench site results/run-a.json`.

The page starts with a per-model ranking. For a consolidated report, it selects the best-covered saved result for each task so retries are not counted twice. It ranks by correct answers among evaluated exact-answer cases and shows request errors separately. **Hide major errors** filters models with at least two request errors or missing task coverage; wrong answers never trigger that filter. **Compare models** lets you select two models and inspect their task scores side by side.

The static report uses the warm Ygaraty web app palette and embeds locally licensed Fraunces and IBM Plex fonts. Each run in the evidence section can be opened separately, so a consolidated page remains navigable without loading external assets.

## Tasks and checks

| Task | What it tests | Automated check |
|---|---|---|
| Multilingual Cycle | A 12-word Portuguese/German/English sequence | Word count and conservative lexicon hints; language and meaning need human review |
| Queue Transform | Ordered `push`/`pop` operations | Replay to exact target; note whether the path is shortest |
| Ledger Updates | Sequential arithmetic with rejected overdrafts | Exact balance and rejected-operation list |
| Evidence Selection | Choose relevant observations | Exact statement numbers |
| Calendar Constraints | Choose an available meeting start | Exact interval solver |
| String Transformation | Apply ordered reverse, rotate, and replace operations | Exact final string |
| Rule Precedence | Apply overriding rules in order | Exact final label |
| State Tracking | Track objects through moves, swaps, and removals | Exact object locations |
| Dependency Scheduling | Choose a valid prerequisite order | Exact lexicographically first order |
| Minimal Repair | Satisfy bit constraints with the fewest flips | Exact result with tie break |
| Counterexample | Find the first item violating a universal claim | Exact position or null |
| Information Gathering | Choose the most informative yes/no question | Exact question number |
| Matrix Vector Multiplication | Multiply a 3×3 integer matrix by a column vector | Exact three-entry result |
| Row Vector × Matrix 10×10 | Multiply a 1×10 row vector by a 10×10 matrix | Exact ten-entry result |
| Retroactive State Correction | Replace an earlier event and replay state changes | Exact object locations |
| Final Rule Precedence | Apply ordered rules, stopping at a matching final rule | Exact label |
| Minimum Counterexample | Find the smallest integer satisfying A but violating B | Exact integer or null |
| Precedence Feasibility | Find a valid order or detect a cycle | Exact order or impossible |
| Conditional Shortest Route | Find a shortest path after an edge becomes unavailable | Exact path |
| Mode Switch String Machine | Toggle modes, transform characters, and delete even emissions | Exact string |

The nineteen deterministic tasks have an exact-answer total. Multilingual word count is shown separately; it is **not** a multilingual accuracy score. This project has no interactive games or agent orchestration. The original six tasks are based on the earlier Simple Tasks suite; later tasks were added here. Queue Transform's prompt was revised to remove a misleading JSON example, so compare that task across projects only after checking protocol differences.

Run local tests without API calls:

```sh
uv run python -m unittest discover -s tests -q
```

The prepared [eight-model OpenRouter matrix](configs/openrouter-eight-2026-12-14.json) defaults to a 48-call fast check with four models active at once. Preview it with `uv run python -m quick_bench matrix --config configs/openrouter-eight-2026-12-14.json --plan`. Run it after setting `OPENROUTER_API_KEY`; add `--full` for 576 calls across the eight models. The `~...-latest` aliases can resolve to different model versions over time; each response records the served model ID.

The [new-task eight-model matrix](configs/openrouter-eight-new-tasks-2026-12-14.json) runs the six added tasks with four models active at once (48 calls). It increases output limits for the three models that exhausted the original cap in calibration.

The [matrix-vector config](configs/openrouter-eight-matrix-vector-2026-12-14.json) runs 12 matrix cases on each of the same eight models (96 calls). Case 0 uses the identity matrix; the remaining cases include diagonal, permutation, sparse, signed, and dense matrices.

The [10×10 row-vector config](configs/openrouter-eight-row-vector-10x10-2026-12-14.json) is a separate task: a 1×10 row vector multiplied on the left by a 10×10 matrix. Its separate task ID preserves the earlier 3×3 results and makes the operation order explicit.
In a completed local 10×10 run, each of eight models received 12 cases. One Kimi response in the first run was truncated; the resumed result reused successful cases and retried that case with a higher output cap.

The [six-challenge matrix](configs/openrouter-eight-six-challenges-2026-12-14.json) selects the new retroactive correction, final-rule, counterexample, feasibility, conditional-route, and string-machine tasks. Its default fast profile plans 48 calls across eight models; use `--full` for 576 distinct cases. These tasks have local reference checks and copyable prompts in [TASKS.md](TASKS.md).

In a completed local six-challenge run, 576/576 calls finished with no request errors. GPT-6.3 Astra, Gemini Neon, Kimi Pro, Qwen4 Max, and DeepSeek V4.1 Flash scored 72/72; Qwen4 35B A3B and Inkling 2 Mini scored 70/72; Pixtral Large scored 21/72. These are descriptive scores for 12 generated cases per task, not evidence that the five perfect-scoring models would remain perfect on new cases or paraphrases. Run outputs are excluded from this repository; generate your own under `results/`.
