# Quick Bench

[**View the live leaderboard →**](https://felipecruz.github.io/quick-bench/) · [Try the tasks](TASKS.md)

**Which everyday tasks can a language model handle reliably, and where does it start making mistakes?**

Quick Bench helps you choose a model for the work you care about. Give local and hosted models the same short text problems, then compare their answers, speed, token use and reported cost. You can inspect every prompt and see exactly how the answer was checked.

For example, can a model update a balance, skip a payment that would overdraw the account, and still process the next payment? Try the [ledger example](TASKS.md#ledger-updates) in any chat, then check the answer yourself.

## What we test

| Suite | What a correct answer shows | Try a task |
|---|---|---|
| Foundations · 20 tasks | The model can follow rules in order, keep track of changes and respect constraints. | [Track objects](TASKS.md#state-tracking) · [Find a meeting time](TASKS.md#calendar-constraints) |
| Workflows · 12 tasks | The model can apply those skills to small assistant, data and software problems. | [Plan errands](TASKS.md#optimal-errands) · [Handle duplicate events](TASKS.md#duplicate-event-delivery) · [Roll back a transaction](TASKS.md#transaction-rollback) |
| Cognition · 24 tasks | The model can infer a rule, reason about space or uncertainty, and distinguish what different people know. | [Discover a pattern](TASKS.md#hidden-transformation) · [Rotate a grid](TASKS.md#mental-rotation) · [Track who saw a message](TASKS.md#information-visibility) |

[Browse all 56 prompts and reference answers](TASKS.md). Code checks 55 tasks automatically. The [multilingual task](TASKS.md#multilingual-cycle) checks format separately and needs human review for language and meaning.

## Run your first test

Install [uv](https://docs.astral.sh/uv/) and use Python 3.10 or newer. From the project folder, set your endpoint, model ID and key. This example makes **three requests** through OpenRouter. For a local server, use its OpenAI-compatible base URL and model ID.

```sh
uv sync --locked
export BENCH_URL='https://openrouter.ai/api/v1'
export BENCH_MODEL='replace-with-model-id'
export BENCH_KEY='replace-with-api-key'

uv run python -m quick_bench run \
  --base-url "$BENCH_URL" --model "$BENCH_MODEL" --key-env BENCH_KEY \
  --tasks ledger_updates,transaction_rollback,mental_rotation --fast \
  --output results/first.json
```

Open `results/first.html` in your browser to see the prompts, replies and checks. Quick Bench saves progress after each case. Use a fresh output filename for each run.

To test a whole suite, replace the comma-separated names with `foundations`, `workflows`, `cognition` or `all`.

| Cases per model | Foundations | Workflows | Cognition | All |
|---|---:|---:|---:|---:|
| `--fast` · one per task | 20 | 12 | 24 | 56 |
| `--full` · 12 per task | 240 | 144 | 288 | 672 |

Single-model runs default to full. Workflows and cognition have three cases each at easy, moderate, hard and extreme. Fast mode samples the first easy case. The levels reflect problem size and dependencies. We’re still measuring how difficult they are for models.

## Compare models

Copy [models.example.json](models.example.json) to `models.local.json`. Edit the targets and set the environment variables named in `api_key_env`. Keep keys out of the file.

```sh
uv run python -m quick_bench matrix --config models.local.json --plan
uv run python -m quick_bench matrix --config models.local.json --output results/matrix.json
uv run python -m quick_bench consolidate
```

The first command previews the request count without calling a model. After consolidation, open `results/benchmark_simple.html` for the leaderboard or `results/benchmark.html` to compare two models task by task.

## Scores

Start with **accuracy on the tasks you care about**. Then check how many replies finished and followed the requested format. A model that returns the wrong number needs a different investigation from one that runs out of tokens before answering.

The leaderboard counts evaluated cases. Strict accuracy includes failed requests. Compare models on the same cases and settings, especially when error rates differ.

<details>
<summary>Repeats, prompt variations and interrupted runs</summary>

- `--repeat 3` runs each prompt three times to check consistency.
- `--robustness` doubles the calls by pairing each prompt with a version containing an irrelevant detail.
- `--seed 7` generates a different set of cognition inputs. Use the same seed across models.
- To resume a matrix, add `--resume-from results/matrix.json` and choose a new output path. The runner keeps completed and truncated replies. It retries connection resets after 1, 2 and 4 seconds.

</details>

<details>
<summary>Score definitions and model settings</summary>

The CLI and detailed HTML show model diagnostics. JSON saves them under `summary.metrics` and `summary.tasks.<name>.metrics`. These scores cover exact-answer tasks only. The multilingual task has a separate format check.

| Metric | Definition |
|---|---|
| Strict accuracy | Verifier passes divided by attempted cases, including request failures |
| Semantic accuracy | Correct among interpretable answers. A bare JSON value can recover a missing single-field wrapper. Check `unresolved` for excluded replies |
| Format compliance | Fraction of completed replies accepted by the task parser, including supported Markdown fences |
| Completion | Replies reaching verification divided by attempts |
| Consistency | Pairwise agreement of normalized JSON answers across repeats of the same case and variant, including identical wrong answers |
| Robustness | Fraction of correct baselines that still pass with the distractor, among recorded pairs |
| Complexity tolerance | Highest consecutive level from easy with at least 80% strict accuracy at each level, using full baseline coverage of scaled tasks |
| Efficiency | Strict passes per 1,000 tokens, reported USD and summed request second, using recorded final attempts |

Undefined scores are `null`, including efficiency with missing or zero total usage for that measure. Overall scores pool both variants unless specified. The compact leaderboard still uses evaluated cases. Compare runs with matching tasks, seeds and trial settings.

### Model identity

Use `--display-name "Qwen3.5 4B"`, `--deployment local` and `--quantization Q4_K_M` or set `display_name`, `deployment` and `quantization` in a matrix target. Use the actual weight format. These labels do not change inference.

Reports group by model ID, deployment and quantization. Private and loopback addresses default to local. Override this for remote proxies. For local models, Quick Bench reads the matching entry in `/v1/models`. Ygaraty WebGPU reports the launch setting when available. Explicit overrides take priority, followed by endpoint metadata and model ID tags. Missing formats stay unknown.

</details>

## Update the public leaderboard

Run `uv run python -m quick_bench publish` to rebuild `docs/index.html` from local runs. Review the page before pushing it to `main`. GitHub Pages serves the `docs/` folder. Keep raw reports in `results/`. The exporter includes only approved model names, deployment types, weight formats, task names and score counts. Add new public models in [public.py](quick_bench/public.py).

## Contributing

Contributions are welcome. A small problem with a clear answer, a verifier fix or an independent run all help. Run the tests with `uv run python -m unittest discover -s tests -q`.
