"""Compact offline leaderboard for consolidated results."""
import json
from urllib.parse import quote

from .site import _comparison_data, _html, _style


def render_simple(data, report):
    scores = _comparison_data(data["results"], data["tasks"])
    live = data.get("live")
    refresh = '<meta http-equiv="refresh" content="15">' if live else ""
    progress = f'<strong>Live · {_html(live)} </strong>' if live else ""
    payload = json.dumps(scores, ensure_ascii=False).replace("<", "\\u003c")
    return f"""<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
{refresh}<title>Quick Bench · Leaderboard</title><style>{_style()}
{CSS}</style><main>
<nav class="topbar"><span class="brand"><i class="brand-dot"></i>Quick Bench</span>
<a href="{_html(quote(report))}">Full report ↗</a></nav>
<p class="muted">{progress}{len(scores['models'])} models · {len(scores['tasks'])} tasks · Accuracy counts correct answers across evaluated cases.
Each task uses its best-covered run. Errors and multilingual format checks are excluded from overall accuracy.</p>
<div class="tools"><h2>Leaderboard</h2><select id="deployment" aria-label="Deployment"><option value="">All deployments</option><option value="local">Local</option><option value="remote">Remote</option></select><select id="task" aria-label="Rank by task"><option value="">Overall accuracy</option></select></div>
<p id="note" class="muted"></p>
<div class="table-wrap"><table aria-label="Model ranking"><thead><tr><th>#</th><th>Model</th><th id="metric">Accuracy</th>
<th>Correct / evaluated</th><th>Tasks evaluated</th><th>Errors</th></tr></thead><tbody id="rows"></tbody></table></div>
<div class="tools"><h2>Accuracy by task</h2><span class="muted">Select a task to rank models · — No score</span></div>
<div class="table-wrap grid"><table aria-label="Accuracy by task" id="matrix"></table></div>
</main><script type="application/json" id="scores">{payload}</script><script>{SCRIPT}</script></html>"""


CSS = """
main{max-width:1280px;padding:0 24px 40px}
.topbar{min-height:48px}.topbar a{color:var(--accent);font-size:13px;text-decoration:none}
p,.tools span{font-size:13px;line-height:1.45}
.tools{display:flex;align-items:center;justify-content:space-between;gap:8px;flex-wrap:wrap;margin:18px 0 9px}
h2{margin-right:auto!important;font-size:1.45rem;margin:0}
select{font:500 13px var(--font-sans);background:var(--panel);color:var(--text);border:1px solid var(--line);padding:6px 10px;border-radius:5px;max-width:100%}
th,td{padding:6px 10px;text-align:right}
td{font:12px var(--font-mono)}th:nth-child(2),tbody th{text-align:left}
tbody th{font-size:14px}td:first-child{color:var(--muted)}
td:nth-child(3){font-weight:600;color:var(--forest)}
.bar{display:inline-block;width:clamp(70px,12vw,150px);height:6px;background:var(--surface);margin-right:12px;border-radius:4px;vertical-align:middle;overflow:hidden}
.bar i{display:block;height:100%;background:var(--forest)}
.grid{max-height:72vh}
.grid table{border-collapse:separate;border-spacing:0;min-width:100%}
.grid th{position:sticky;left:0;background:var(--panel);min-width:194px;text-align:left}
.grid thead th{top:0;left:auto;z-index:1;min-width:78px;max-width:102px;white-space:normal;overflow-wrap:anywhere;letter-spacing:0;text-transform:none;text-align:center;background:var(--surface)}
.grid thead th:first-child{left:0;z-index:2;text-align:left}
.grid td{border-left:2px solid var(--panel);text-align:center;color:var(--text);font-weight:400}
.grid button{padding:0;border:0;background:none;color:var(--text);font:500 13px var(--font-sans);white-space:normal;text-align:left}
.grid button:hover,.grid button[aria-pressed=true]{color:var(--accent);text-decoration:underline}
@media(max-width:700px){main{padding:0 10px 24px}table{min-width:620px}.bar{display:none}th,td{padding:6px}tbody th{max-width:150px;overflow-wrap:anywhere}.grid th{min-width:132px}}
"""

SCRIPT = """
const {models,tasks,labels}=JSON.parse(document.getElementById('scores').textContent);
const deployment=document.getElementById('deployment');
function modelCell(row,key){
  const label=labels[key];
  const th=node(row,'th',label.name);
  th.title=label.id||key;
  node(th,'small',label.detail);
  return th;
}
const picker=document.getElementById('task');
const exact=tasks.filter(t=>!t.formatOnly);
const label=t=>t.id.replaceAll('_',' ').replace(/\\b\\w/g,c=>c.toUpperCase())+(t.formatOnly?' (format only)':'');
function node(parent,tag,text){
  const el=document.createElement(tag);
  el.textContent=text;
  parent.append(el);
  return el;
}
function rank(group){
  return Object.entries(models).filter(([key])=>!deployment.value||labels[key].deployment===deployment.value).map(([name,scores])=>{
    let n=0,passed=0,errors=0,count=0;
    for(const task of group){
      const s=scores[task.id];
      if(!s)continue;
      const evaluated=s.attempted-s.errors;
      n+=evaluated;
      if(evaluated)count++;
      passed+=s.passed;
      errors+=s.errors;
    }
    return {name,n,passed,errors,count,rate:n?passed/n:-1};
  }).sort((a,b)=>b.rate-a.rate||b.n-a.n||a.name.localeCompare(b.name));
}
function draw(){
  const task=tasks.find(t=>t.id===picker.value);
  const group=task?[task]:exact;
  document.getElementById('metric').textContent=task?.formatOnly?'Format pass':'Accuracy';
  document.getElementById('note').textContent=task?task.description:'Coverage varies across models. Compare case counts before interpreting ranks.';
  const rows=document.getElementById('rows');
  rows.replaceChildren();
  let prev=-2,place=0;
  rank(group).forEach(({name,n,passed,errors,count,rate},i)=>{
    if(rate!==prev)place=i+1;
    prev=rate;
    const row=rows.insertRow();
    node(row,'td',n?place:'—');
    modelCell(row,name).scope='row';
    const cell=node(row,'td','');
    if(n){
      const bar=node(cell,'span','');
      bar.className='bar';
      node(bar,'i','').style.width=rate*100+'%';
    }
    cell.append(n?(rate*100).toFixed(1)+'%':'—');
    node(row,'td',n?passed+' / '+n:'—');
    node(row,'td',count+' / '+group.length);
    node(row,'td',errors);
  });
  document.querySelectorAll('#matrix button').forEach(b=>b.setAttribute('aria-pressed',String(b.value===picker.value)));
}
const matrix=document.getElementById('matrix');
const head=matrix.createTHead().insertRow();
node(head,'th','Task');
const order=rank(exact);
for(const m of order)modelCell(head,m.name);
const body=matrix.createTBody();
for(const t of [...exact,...tasks.filter(t=>t.formatOnly)]){
  picker.add(new Option(label(t),t.id));
  const row=body.insertRow();
  const button=node(node(row,'th',''),'button',label(t));
  button.title=t.description;
  button.value=t.id;
  button.onclick=()=>{picker.value=t.id;draw();picker.focus();window.scrollTo(0,0)};
  for(const {name} of order){
    const score=models[name][t.id];
    const n=score?score.attempted-score.errors:0;
    const rate=n?score.passed/n:0;
    const cell=node(row,'td',n?Math.round(rate*100)+'%':'—');
    cell.title=name+' · '+(n?score.passed+'/'+n:'No score')+' · '+(score?.errors||0)+' errors';
    if(n)cell.style.background='color-mix(in oklch, '+(rate>=.5?'var(--forest)':'var(--accent)')+' '+(6+Math.abs(rate-.5)*46)+'%, var(--panel))';
  }
}
deployment.onchange=()=>{
  order.forEach(({name},i)=>{
    const hidden=deployment.value && labels[name].deployment!==deployment.value;
    for(const row of matrix.rows)row.cells[i+1].hidden=Boolean(hidden);
  });
  draw();
};
picker.onchange=draw;
draw();
"""
