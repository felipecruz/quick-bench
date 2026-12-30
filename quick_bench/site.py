"""Render a complete, self-contained HTML benchmark report from saved JSON."""
import base64
from datetime import datetime, timezone
from functools import lru_cache
from html import escape
import json
from pathlib import Path
from typing import Any

from .identity import report_rows, metadata
from .tasks import DESCRIPTIONS


def _html(value: Any) -> str:
    return escape(str(value if value is not None else ""), quote=True)


@lru_cache(maxsize=1)
def _style() -> str:
    root = Path(__file__).parent
    fonts = (("Fraunces", "fraunces.woff2", "100 900"),
             ("IBM Plex Sans", "ibm-plex-sans.woff2", "400 600"),
             ("IBM Plex Mono", "ibm-plex-mono-400.woff2", "400"))
    faces = []
    for family, filename, weight in fonts:
        encoded = base64.b64encode((root / "assets" / filename).read_bytes()).decode("ascii")
        faces.append(f'@font-face{{font-family:"{family}";font-weight:{weight};font-display:swap;'
                     f'src:url(data:font/woff2;base64,{encoded}) format("woff2")}}')
    return "\n".join(faces) + "\n" + (root / "site.css").read_text()


def _score(score: dict | None, task: str) -> str:
    if not score or not score.get("attempted"):
        return "—"
    count = score["format_passed"] if task == "multilingual_cycle" else score["passed"]
    suffix = "format" if task == "multilingual_cycle" else "exact"
    return f"{count}/{score['attempted']} <small>{suffix}</small>"


def _case_card(row: dict) -> str:
    verification = row.get("verification") or {}
    verdict = verification.get("status") or row.get("error") or "unverified"
    klass = "pass" if verdict in ("pass", "format_pass") else "fail"
    task = row.get("task", "task").replace("_", " ").title()
    level = (row.get("case") or {}).get("difficulty")
    if level:
        task += f" · {level}"
    expected = verification.get("expected")
    expected_text = json.dumps(expected, ensure_ascii=False, indent=2) if expected is not None else "Not available"
    usage = row.get("usage") or {}
    token_text = usage.get("total_tokens", "unknown")
    return f'''<details class="case">
      <summary><span class="badge {klass}">{_html(verdict)}</span> {_html(task)} · case {_html(row.get("case_id"))} · repeat {_html(row.get("repetition", 0) + 1)} · {_html(row.get("variant","baseline"))} <span class="muted">{_html(token_text)} tokens</span></summary>
      <div class="case-grid">
        <section><h4>Prompt</h4><pre>{_html(row.get("prompt", ""))}</pre></section>
        <section><h4>Response</h4><pre>{_html(row.get("response", ""))}</pre></section>
        <section><h4>Reference / check</h4><pre>{_html(expected_text)}</pre></section>
        <section><h4>Details</h4><pre>{_html(json.dumps(verification or {"error": row.get("error")}, ensure_ascii=False, indent=2))}</pre></section>
      </div>
    </details>'''


def _comparison_data(results: list[dict], tasks: list[str]) -> dict:
    """Use the same best-covered result per model and task as the ranking."""
    results = report_rows(results)
    best: dict[tuple[str, str], tuple[tuple, dict, str]] = {}
    for index, result in enumerate(results):
        target = result.get("target") or {}
        model = result["report_label"]
        scores = (result.get("summary") or {}).get("tasks") or {}
        for task in tasks:
            score = scores.get(task) or {}
            if not score.get("attempted"):
                continue
            priority = (score["attempted"], -(score.get("errors", 0) or 0),
                        result.get("status") == "complete", index)
            key = (model, task)
            if key not in best or priority > best[key][0]:
                best[key] = (priority, score, result.get("source_run") or "Current run")
    models: dict[str, dict] = {}
    for (model, task), (_, score, source) in best.items():
        models.setdefault(model, {})[task] = {
            "passed": score.get("format_passed") if task == "multilingual_cycle" else score.get("passed"),
            "attempted": score.get("attempted", 0),
            "errors": score.get("errors", 0),
            "source": source,
        }
    return {"tasks": [{"id": task, "description": DESCRIPTIONS.get(task, ""),
                       "formatOnly": task == "multilingual_cycle"} for task in tasks],
            "models": models,
            "labels": {r["report_label"]: {"name": r["display"], "detail": r["detail"],
                       "deployment": metadata(r["target"])["deployment"],
                       "id": r["target"].get("model")} for r in results}}


def _ranking(results: list[dict], tasks: list[str], combined: bool) -> str:
    exact_tasks = [task for task in tasks if task != "multilingual_cycle"]
    ranked = []
    if combined:
        best = {}
        for index, result in enumerate(results):
            target = result.get("target") or {}
            model = result["report_label"]
            scores = (result.get("summary") or {}).get("tasks") or {}
            for task in exact_tasks:
                score = scores.get(task) or {}
                attempted = score.get("attempted", 0)
                if not attempted:
                    continue
                priority = (attempted, -(score.get("errors", 0) or 0),
                            result.get("status") == "complete", index)
                key = (model, task)
                if key not in best or priority > best[key][0]:
                    best[key] = (priority, score)
        models = sorted({model for model, _ in best})
        for model in models:
            scores = [best[(model, task)][1] for task in exact_tasks if (model, task) in best]
            passed = sum(score.get("passed", 0) or 0 for score in scores)
            attempted = sum(score.get("attempted", 0) or 0 for score in scores)
            errors = sum(score.get("errors", 0) or 0 for score in scores)
            evaluated = attempted - errors
            coverage = len(scores)
            status = "complete" if coverage == len(exact_tasks) and errors == 0 else "partial"
            major = errors >= 2 or coverage < len(exact_tasks)
            ranked.append((model, f"Best-covered task results · {coverage}/{len(exact_tasks)} tasks",
                           passed, attempted, evaluated, errors, status, major))
        description = ("Across saved runs, each model uses its best-covered result per task. "
                       "Retries are not double-counted. Different task sets may have different case counts.")
    else:
        for result in results:
            target = result.get("target") or {}
            model = result["report_label"]
            summary = result.get("summary") or {}
            passed = summary.get("exact_passed", 0)
            attempted = summary.get("exact_attempted", 0)
            errors = sum((score or {}).get("errors", 0) for task, score in (summary.get("tasks") or {}).items()
                         if task != "multilingual_cycle")
            evaluated = attempted - errors
            status = result.get("status") or "pending"
            major = errors >= 2 or status != "complete"
            ranked.append((model, "Current run", passed, attempted, evaluated, errors, status, major))
        description = "Ranked by correct answers among evaluated exact-answer cases; request errors are separate."
    ranked.sort(key=lambda item: (-(item[2] / item[4] if item[4] else -1), -item[4], item[0]))
    major_count = sum(item[7] for item in ranked)
    rows = "".join(
        f'<tr class="rank-row{" major-error" if major else ""}"><td class="compare-pick"><input type="checkbox" '
        f'class="model-check" value="{_html(model)}" aria-label="Compare {_html(model)}" onchange="selectModel(this)"></td>'
        f'<td>{number}</td><th scope="row">{_html(model)}<small>{_html(source)}</small></th>'
        f'<td>{passed}/{evaluated}</td><td>{attempted}</td><td>{errors}</td><td>{_html(status)}</td></tr>'
        for number, (model, source, passed, attempted, evaluated, errors, status, major) in enumerate(ranked, 1))
    return (f'<section class="ranking" id="ranking"><div class="ranking-head"><div><h2>Model ranking</h2>'
            f'<p class="muted">{_html(description)}</p></div>'
            f'<div class="ranking-actions"><button type="button" id="compare-toggle" aria-pressed="false" onclick="toggleCompare()">Compare models</button>'
            f'<button type="button" id="error-filter" data-count="{major_count}" aria-pressed="false" onclick="toggleErrorFilter()">Hide major errors ({major_count})</button></div></div>'
            f'<p class="compare-hint" id="compare-hint" hidden>Select two model checkboxes to compare them task by task.</p>'
            f'<div class="table-wrap"><table><thead><tr><th class="compare-pick"><span class="sr-only">Select</span></th><th>#</th><th>Model</th><th>Accuracy</th><th>Cases attempted</th>'
            f'<th>Request errors</th><th>Status</th></tr></thead><tbody>{rows}</tbody></table></div>'
            f'<p class="ranking-note muted">Major errors: at least two request errors or missing task coverage. Wrong answers do not trigger this filter.</p></section>')

def render_page(data: dict) -> str:
    results = report_rows(data.get("results", []))
    tasks = data.get("tasks", [])
    expected = data.get("expected_calls") or len(results) * len(tasks) * (1 if data.get("fast") else 12) * data.get("repeat", 1)
    completed = data.get("completed_calls")
    if completed is None:
        completed = sum(len(result.get("cases", [])) for result in results if result)
    status = data.get("status") or ("complete" if all(result.get("status") == "complete" for result in results) else "partial")
    exact_passed = sum((result.get("summary") or {}).get("exact_passed", 0) for result in results if result)
    exact_attempted = sum((result.get("summary") or {}).get("exact_attempted", 0) for result in results if result)
    tokens = sum((result.get("summary") or {}).get("reported_tokens", 0) for result in results if result)
    cost = sum((result.get("summary") or {}).get("reported_cost_usd", 0) for result in results if result)
    cost_covered = sum((result.get("summary") or {}).get("calls", 0) - (result.get("summary") or {}).get("calls_without_cost", 0) for result in results if result)
    is_combined = data.get("kind") == "consolidated"
    ranking = _ranking(results, tasks, is_combined)
    comparison_json = json.dumps(_comparison_data(results, tasks), ensure_ascii=False).replace("<", "\\u003c")
    source_rows = "".join(f'<li><code>{_html(item["source"])}</code> · {_html(item["status"])} · {_html(item["target_count"])} target(s)</li>' for item in data.get("sources", []))
    source_section = f'<section class="section"><h2>Source runs</h2><ul class="sources">{source_rows}</ul></section>' if is_combined else ""
    protocol_note = '<p class="warning">Source runs have different task-source hashes. Check prompts and cases before comparing scores.</p>' if data.get("mixed_protocols") else ""
    model_summary = ""
    if is_combined:
        grouped = {}
        for result in results:
            target = result.get("target") or {}
            model = result["report_label"]
            entry = grouped.setdefault(model, {"runs": 0, "passed": 0, "attempted": 0,
                                               "calls": 0, "tokens": 0, "cost": 0.0,
                                               "missing_cost": 0})
            summary = result.get("summary") or {}
            entry["runs"] += 1
            for key, source in (("passed", "exact_passed"), ("attempted", "exact_attempted"),
                                ("calls", "calls"), ("tokens", "reported_tokens"),
                                ("cost", "reported_cost_usd"), ("missing_cost", "calls_without_cost")):
                entry[key] += summary.get(source, 0) or 0
        summary_rows = "".join(
            f'<tr><th scope="row">{_html(model)}</th><td>{item["passed"]}/{item["attempted"]}</td>'
            f'<td>{item["runs"]}</td><td>{item["calls"]}</td><td>{item["tokens"]:,}</td>'
            f'<td>${item["cost"]:.6f}{" + unknown" if item["missing_cost"] else ""}</td></tr>'
            for model, item in sorted(grouped.items()))
        model_summary = (f'<section class="section"><h2>Totals by model</h2><p class="muted">All saved attempts are counted, including retries. '
                         f'These totals are descriptive and may include different settings or cases.</p>'
                         f'<div class="table-wrap"><table><thead><tr><th>Model</th><th>Exact</th><th>Runs</th>'
                         f'<th>Calls</th><th>Tokens</th><th>Known cost</th></tr></thead><tbody>{summary_rows}</tbody></table></div></section>')
    refresh = '<meta http-equiv="refresh" content="5">' if status == "running" else ""
    headings = "".join(f"<th title=\"{_html(DESCRIPTIONS.get(task, task))}\">{_html(task.replace('_', ' ').title())}</th>" for task in tasks)
    rows = []
    details = []
    for result in results:
        if not result:
            continue
        target = result.get("target") or {}
        summary = result.get("summary") or {}
        scores = summary.get("tasks") or {}
        cells = "".join(f"<td>{_score(scores.get(task), task)}</td>" for task in tasks)
        source = result.get("source_run")
        source_label = f'<small title="{_html(source)}">Run: {_html(source)}</small>' if source else ""
        rows.append(f'<tr><th scope="row">{_html(result["report_label"])}<small>{_html(target.get("model") or "Pending model discovery")}</small>{source_label}</th>{cells}<td>{_html(result.get("status", "pending"))}</td></tr>')
        if summary.get("metrics"):
            from .metrics import describe
            source_label += f'<p>{_html(describe(summary["metrics"]))}</p>'
        levels = summary.get("difficulty", {})
        breakdown = " · ".join(f"{level.title()} {score['passed']}/{score['evaluated']}"
                               for level, score in levels.items())
        if breakdown:
            source_label += f'<p>Scores by difficulty (evaluated cases) · {_html(breakdown)}</p>'
        cases = "\n".join(_case_card(case) for case in result.get("cases", []))
        if not cases:
            cases = '<p class="muted">No calls recorded yet.</p>'
        details.append(f'<details class="model"><summary><span><h3>{_html(result["report_label"])}</h3>'
                       f'<small>{_html(target.get("model") or "Pending model discovery")} · '
                       f'{_html(result.get("status", "pending"))}</small></span></summary>'
                       f'<div class="model-body"><p class="muted">{_html(target.get("base_url", ""))}</p>'
                       f'{source_label}{cases}</div></details>')
    width = max(0, min(100, round(100 * completed / expected))) if expected else 0
    updated = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    return f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">{refresh}
<title>Quick Bench · Results</title>
<style>{_style()}
</style></head><body><main>
<nav class="topbar" aria-label="Page sections"><a class="brand" href="#top"><span class="brand-dot"></span>Quick Bench</a><div class="navlinks"><a href="#ranking">Ranking</a><a href="#comparison">Comparison</a><a href="#evidence">Evidence</a></div></nav>
<div class="hero" id="top"><div class="eyebrow">Text capability benchmark · static report</div><h1>Quick Bench</h1><p class="lede">{len(tasks)} small tasks, exact checks where possible, and every prompt and answer available below. Multilingual word format is separate from language correctness.</p><div class="runline"><strong>{_html(status)}</strong><span>{completed}/{expected} calls saved</span><span>{updated}</span></div><div class="progress" style="--progress:{width}%" aria-label="Run progress"><b></b></div></div>
{ranking}
<section class="pair-comparison" id="pair-comparison" hidden aria-live="polite"><div class="section-head"><div><div class="eyebrow">Two-model view</div><h2 id="pair-title">Choose two models</h2><p id="pair-subtitle">Select two model checkboxes in the ranking.</p></div><button type="button" class="quiet-button" onclick="clearComparison()">Clear selection</button></div><div id="pair-content"></div></section>
<div class="metrics"><div class="metric"><strong>{completed}/{expected}</strong><span>Calls saved</span></div><div class="metric"><strong>{exact_passed}/{exact_attempted}</strong><span>Exact answers, deterministic tasks</span></div><div class="metric"><strong>{tokens:,}</strong><span>Reported tokens</span></div><div class="metric"><strong>${cost:.6f}</strong><span>Known provider cost · {cost_covered} calls covered</span></div></div>
{protocol_note}{model_summary}<div class="section" id="comparison"><div class="section-head"><div><h2>Run comparison</h2><p>Task scores for each saved run.</p></div></div><div class="table-wrap"><table><thead><tr><th>Model</th>{headings}<th>Run status</th></tr></thead><tbody>{''.join(rows)}</tbody></table></div></div>
{source_section}
<section class="evidence" id="evidence"><div class="section-head"><div><h2>Case-level evidence</h2><p>Open a run to inspect its prompts, responses, and checks.</p></div></div>{''.join(details)}</section>
<footer>Generated from saved Quick Bench JSON. Scores are descriptive for these cases; missing usage is not assumed free. This page is self-contained and makes no network requests.</footer>
</main><script type="application/json" id="comparison-data">{comparison_json}</script><script>
const comparisonData=JSON.parse(document.getElementById('comparison-data').textContent);
let compareActive=false;
function toggleErrorFilter(){{const section=document.querySelector('.ranking');const button=document.getElementById('error-filter');const hidden=section.classList.toggle('hide-major');button.setAttribute('aria-pressed',String(hidden));button.textContent=hidden?'Show all models':`Hide major errors (${{button.dataset.count}})`;}}
function toggleCompare(){{compareActive=!compareActive;document.body.classList.toggle('compare-active',compareActive);const button=document.getElementById('compare-toggle');button.setAttribute('aria-pressed',String(compareActive));button.textContent=compareActive?'Close comparison':'Compare models';document.getElementById('compare-hint').hidden=!compareActive;document.getElementById('pair-comparison').hidden=!compareActive;if(!compareActive)clearComparison();else{{renderComparison();document.getElementById('ranking').scrollIntoView({{block:'start'}});}}}}
function clearComparison(render=true){{document.querySelectorAll('.model-check').forEach(box=>box.checked=false);if(render)renderComparison();}}
function selectModel(box){{const checked=[...document.querySelectorAll('.model-check:checked')];if(checked.length>2){{box.checked=false;return;}}renderComparison();if(checked.length===2)document.getElementById('pair-comparison').scrollIntoView({{block:'start',behavior:'smooth'}});}}
function element(tag,klass,value){{const node=document.createElement(tag);if(klass)node.className=klass;if(value!==undefined)node.textContent=value;return node;}}
function scoreCell(score,formatOnly){{const cell=element('div','pair-score');if(!score){{cell.append(element('strong','','—'),element('small','','No saved cases'));return cell;}}const evaluated=score.attempted-score.errors;const label=formatOnly?'format passes':'correct';cell.append(element('strong','',`${{score.passed??0}}/${{evaluated}}`),element('small','',`${{label}} · ${{score.errors}} request errors`));return cell;}}
function renderComparison(){{const picked=[...document.querySelectorAll('.model-check:checked')].map(box=>box.value);const section=document.getElementById('pair-comparison');const title=document.getElementById('pair-title');const subtitle=document.getElementById('pair-subtitle');const content=document.getElementById('pair-content');content.replaceChildren();if(picked.length<2){{title.textContent=picked.length?`${{picked[0]}} vs …`:'Choose two models';subtitle.textContent=picked.length?'Select one more model in the ranking.':'Select two model checkboxes in the ranking.';return;}}const [a,b]=picked;title.textContent=`${{a}} vs ${{b}}`;subtitle.textContent='Best-covered saved result for each task. Scores use evaluated cases; request errors are shown separately.';let aWins=0,bWins=0,ties=0,common=0;const list=element('div','pair-task-list');for(const task of comparisonData.tasks){{const left=comparisonData.models[a]?.[task.id];const right=comparisonData.models[b]?.[task.id];const row=element('article','pair-task');const heading=element('div','pair-task-heading');heading.append(element('h3','',task.id.replaceAll('_',' ')),element('p','',task.description));const scores=element('div','pair-task-scores');const leftCell=scoreCell(left,task.formatOnly);const rightCell=scoreCell(right,task.formatOnly);leftCell.prepend(element('span','pair-model-name',a));rightCell.prepend(element('span','pair-model-name',b));scores.append(leftCell,rightCell);if(left&&right){{common++;const ar=(left.passed??0)/(left.attempted-left.errors||1),br=(right.passed??0)/(right.attempted-right.errors||1);if(ar>br){{aWins++;leftCell.classList.add('pair-winner');}}else if(br>ar){{bWins++;rightCell.classList.add('pair-winner');}}else ties++;}}else row.classList.add('pair-missing');row.append(heading,scores);list.append(row);}}const summary=element('div','pair-summary');summary.append(element('div','',`${{common}} shared tasks`),element('div','',`${{aWins}} favor ${{a}}`),element('div','',`${{bWins}} favor ${{b}}`),element('div','',`${{ties}} tied`));content.append(summary,list);}}
</script></body></html>'''
