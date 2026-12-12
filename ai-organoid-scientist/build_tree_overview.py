#!/usr/bin/env python3
"""Build ONE self-contained HTML page (no internet needed) showing the experiment trees of every stage of a run.
    python build_tree_overview.py <run folder> [--out experiment_tree_overview.html]
Click an attempt (a dot) to see its plan, result, error, output, code and figure comments.
"""
import argparse, ast, glob, json, os, re
ap = argparse.ArgumentParser(); ap.add_argument("run"); ap.add_argument("--out", default="experiment_tree_overview.html"); ap.add_argument("--view", type=int, default=-1, help="starting tab: -1 = entire run, 0.. = a stage (testing)"); ap.add_argument("--coder", default=None, help="old runs only (no made_by recorded): model that wrote the nodes, e.g. qwen3-coder-next")
ap.add_argument("--checker", default=None, help="old runs only: model that checked results and plots"); a = ap.parse_args()
base = os.path.join(a.run, "logs", "0-run")
def text(v):
    if isinstance(v, list): return "".join(str(x) for x in v)
    if isinstance(v, str) and v.startswith("["):
        try: return "".join(str(x) for x in ast.literal_eval(v))
        except Exception: return v
    return "" if v is None else str(v)
def metric_text(m):
    if not isinstance(m, dict): return text(m)
    out = []
    for mn in m.get("metric_names", []):
        for d in mn.get("data", []):
            out.append(f"{mn.get('metric_name','metric')} [{d.get('dataset_name','')}]: best {d.get('best_value')}, final {d.get('final_value')}")
        if not mn.get("data"): out.append(f"{mn.get('metric_name','metric')}: no value")
    return "\n".join(out) or "no metric recorded"
stages = []
for f in sorted(glob.glob(os.path.join(base, "stage_*", "tree_data.json"))):
    d = json.load(open(f)); n = len(d.get("layout", [])); name = os.path.basename(os.path.dirname(f))
    get = lambda k, i: (d.get(k) or [None] * n)[i] if i < len(d.get(k) or []) else None
    nodes = []
    for i in range(n):
        et = get("exc_type", i); err = et not in (None, "None", "")
        pa = get("plot_analyses", i) or []
        if isinstance(pa, str):
            try: pa = ast.literal_eval(pa)
            except Exception: pa = [pa]
        nodes.append({"i": i, "xy": d["layout"][i], "err": bool(err), "best": bool(get("is_best_node", i)), "exc": f"{et}: {text(get('exc_info', i))[:300]}" if err else "",
                      "plan": text(get("plan", i)), "code": text(get("code", i)), "out": text(get("term_out", i))[-6000:], "analysis": text(get("analysis", i)),
                      "metric": metric_text(get("metrics", i)), "time": get("exec_time", i), "vlm": text(get("vlm_feedback_summary", i)),
                      "plots": [str(x.get("analysis", x) if isinstance(x, dict) else x)[:500] for x in (pa if isinstance(pa, list) else [pa])][:4],
                      "hyper": get("hyperparam_name", i), "ablation": get("ablation_name", i), "made_by": get("made_by", i)})
    stages.append({"name": name, "nodes": nodes, "edges": d.get("edges", [])})
mbd = json.dumps({"*": {"model": a.coder, "what": "wrote this node's plan and code", "also": [f"results checked by {a.checker} and plots analysed by the same model"] if a.checker else []}} if a.coder else None)
data = json.dumps(stages).replace("</", "<\\/")
html = """<!doctype html><html><head><meta charset="utf-8"><title>Experiment trees</title><style>
:root{color-scheme:light}body{margin:0;font:14px/1.45 -apple-system,Segoe UI,Helvetica,Arial,sans-serif;color:#1a1a1a;background:#f6f7f9}
header{padding:12px 22px 0;background:#fff;border-bottom:1px solid #dde}h1{margin:0;font-size:18px}.sub{color:#667;font-size:12.5px;margin-top:3px}
.legend span{display:inline-block;margin-right:16px}.dot{display:inline-block;width:11px;height:11px;border-radius:50%;margin-right:5px;vertical-align:-1px}
#tabs{display:flex;gap:4px;margin-top:10px;flex-wrap:wrap}#tabs button{border:1px solid #cfd4de;border-bottom:none;background:#eef0f4;padding:8px 16px;border-radius:8px 8px 0 0;font-size:14px;cursor:pointer;color:#334}
#tabs button.on{background:#f6f7f9;font-weight:700;color:#111;border-color:#aab}
main{display:flex;gap:18px;padding:16px 22px;align-items:flex-start}#left{flex:1.5;min-width:0}#right{flex:1;min-width:340px;position:sticky;top:12px;max-height:92vh;overflow:auto;background:#fff;border:1px solid #dde;border-radius:10px;padding:14px 16px}
#grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(380px,1fr));gap:14px}.stage{background:#fff;border:1px solid #dde;border-radius:10px;padding:10px 14px}.stage h2{margin:0 0 2px;font-size:14px}.stage .st{color:#667;font-size:12px}
svg{width:100%;display:block}.node{cursor:pointer}.node circle{stroke:#fff;stroke-width:2}.node:hover circle{stroke:#222}.sel circle{stroke:#222;stroke-width:3}
pre{white-space:pre-wrap;background:#f3f4f6;border-radius:6px;padding:8px;font-size:12px;max-height:260px;overflow:auto}details{margin:8px 0}summary{cursor:pointer;font-weight:600}
@media(max-width:1000px){main{flex-direction:column}#left{width:100%;flex:none}#right{position:static;max-height:none;min-width:0;width:100%;box-sizing:border-box}#grid{grid-template-columns:1fr}}
h3{margin:12px 0 4px;font-size:13px;color:#445}.tag{display:inline-block;padding:1px 8px;border-radius:9px;font-size:12px;color:#fff}.muted{color:#778}.flow{margin:0 0 12px;font-size:13px;color:#445}
</style></head><body><header><h1>Experiment trees - the entire run</h1><div class="sub">Each dot is one attempt by the agent; lines run from an attempt to the attempts built from it. Pick a tab, then click a dot for details.</div>
<div class="sub legend" style="margin-top:6px"><span><i class="dot" style="background:#2f7de1"></i>ran</span><span><i class="dot" style="background:#e5484d"></i>crashed</span><span><i class="dot" style="background:#f5a524"></i>chosen as best of its stage</span></div><div id="tabs"></div></header>
<main><div id="left"></div><div id="right"><div class="muted">Click a dot to see that attempt.</div></div></main>
<script>const STAGES=__DATA__;const DEFAULT_VIEW=__VIEW__;window.MADE_BY_DEFAULT=__MBD__;
function madeByHtml(n){const m=n.made_by||(window.MADE_BY_DEFAULT&&window.MADE_BY_DEFAULT["*"]);if(!m)return"";
 return `<div style="background:#fff8e1;border:1px solid #e0c060;border-radius:8px;padding:6px 10px;margin-bottom:8px"><div style="font-size:15px"><b>Made by:</b> ${esc(m.model)}</div>`+
 (m.what?`<div class="muted">${esc(m.what)}</div>`:"")+((m.also&&m.also.length)?`<div class="muted" style="font-size:12px">(${m.also.map(esc).join("; ")})</div>`:"")+
 ((m.tag&&m.tag!==m.model)||m.when?`<div class="muted" style="font-size:11px">${m.tag&&m.tag!==m.model?"name in the pipeline: "+esc(m.tag):""}${m.when?" &middot; "+esc(m.when):""}</div>`:"")+`</div>`}

const esc=s=>String(s==null?"":s).replace(/[&<>]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;"}[c]));
const left=document.getElementById("left"),right=document.getElementById("right"),tabs=document.getElementById("tabs");let selEl=null,view=DEFAULT_VIEW;
const seen={};STAGES.forEach(s=>{const m=s.name.match(/^stage_(\\d+)/);const k=m?m[1]:"?";seen[k]=(seen[k]||0)+1;s.label="Stage "+k+(seen[k]>1?String.fromCharCode(96+seen[k]):"");});
function color(n){return n.best?"#f5a524":(n.err?"#e5484d":"#2f7de1")}
function show(s,n,el){if(selEl)selEl.classList.remove("sel");el.classList.add("sel");selEl=el;
 const st=n.err?'<span class="tag" style="background:#e5484d">crashed</span>':'<span class="tag" style="background:#2f7de1">ran</span>';
 right.innerHTML=`${madeByHtml(n)}<div><b>${esc(s.label)}</b> <span class="muted">${esc(s.name.replace(/_/g," "))}</span><br>attempt ${n.i} ${st}${n.best?' <span class="tag" style="background:#f5a524">best of stage</span>':''}</div>
 <div class="muted">run time ${n.time!=null?Math.round(n.time*10)/10+" s":"n/a"}${n.hyper&&n.hyper!="None"?" &middot; tuning: "+esc(n.hyper):""}${n.ablation&&n.ablation!="None"?" &middot; ablation: "+esc(n.ablation):""}</div>
 ${n.exc?`<h3>Error</h3><pre>${esc(n.exc)}</pre>`:""}<h3>What it tried (plan)</h3><div>${esc(n.plan)||"<span class=muted>none</span>"}</div>
 <h3>Result</h3><pre>${esc(n.metric)}</pre>${n.analysis?`<h3>Analysis</h3><div>${esc(n.analysis)}</div>`:""}
 ${n.vlm?`<h3>Figure comments</h3><div>${esc(n.vlm)}</div>`:""}${n.plots.length?`<details><summary>Per-plot notes (${n.plots.length})</summary>${n.plots.map(p=>"<p>"+esc(p)+"</p>").join("")}</details>`:""}
 <details><summary>Program output</summary><pre>${esc(n.out)||"none"}</pre></details><details><summary>Code</summary><pre>${esc(n.code)}</pre></details>`;right.scrollTop=0}
function card(s,big){const W=big?900:520,hmax=Math.max(...s.nodes.map(n=>n.xy[1]),0),H=70+hmax*(big?260:170),P=big?50:34;const X=n=>P+(W-2*P)*n.xy[0],Y=n=>P+(H-2*P)*(hmax>0?n.xy[1]/hmax:0.5*0+0);
 const div=document.createElement("div");div.className="stage";const bad=s.nodes.filter(n=>n.err).length;
 div.innerHTML=`<h2>${esc(s.label)} <span class="muted" style="font-weight:400">${esc(s.name.replace(/^stage_\\d+_/,"").replace(/_/g," "))}</span></h2><div class="st">${s.nodes.length} attempts, ${bad} crashed, ${s.edges.length} links</div>`;
 const svg=document.createElementNS("http://www.w3.org/2000/svg","svg");svg.setAttribute("viewBox",`0 0 ${W} ${H}`);
 s.edges.forEach(([a,b])=>{const A=s.nodes[a],B=s.nodes[b];if(!A||!B)return;const l=document.createElementNS(svg.namespaceURI,"line");l.setAttribute("x1",X(A));l.setAttribute("y1",Y(A));l.setAttribute("x2",X(B));l.setAttribute("y2",Y(B));l.setAttribute("stroke","#9aa3b2");l.setAttribute("stroke-width","2");svg.appendChild(l)});
 s.nodes.forEach(n=>{const g=document.createElementNS(svg.namespaceURI,"g");g.setAttribute("class","node");const r=(n.best?15:12)*(big?1.3:1);g.innerHTML=`<circle cx="${X(n)}" cy="${Y(n)}" r="${r}" fill="${color(n)}"></circle><text x="${X(n)}" y="${Y(n)+4}" text-anchor="middle" font-size="${big?14:11}" fill="#fff" font-weight="700">${n.i}</text>`;
  g.addEventListener("click",()=>show(s,n,g));svg.appendChild(g)});div.appendChild(svg);return div}
function render(){left.innerHTML="";selEl=null;[...tabs.children].forEach((b,i)=>b.classList.toggle("on",i===view+1));
 if(view<0){const f=document.createElement("div");f.className="flow";f.innerHTML="<b>Flow:</b> "+STAGES.map(s=>esc(s.label)).join(" &rarr; ")+" &nbsp;(the best attempt of each stage carries on into the next)";left.appendChild(f);const g=document.createElement("div");g.id="grid";STAGES.forEach(s=>g.appendChild(card(s,false)));left.appendChild(g)}
 else left.appendChild(card(STAGES[view],true))}
const mk=(t,v)=>{const b=document.createElement("button");b.textContent=t;b.onclick=()=>{view=v;render()};tabs.appendChild(b)};
mk("Entire run",-1);STAGES.forEach((s,i)=>mk(s.label,i));render();
</script></body></html>""".replace("__DATA__", data).replace("__VIEW__", str(a.view)).replace("__MBD__", mbd)
open(a.out, "w", encoding="utf-8").write(html); print(f"wrote {a.out}  ({len(html)//1000} KB): " + ", ".join(f"{s['name'][:14]}={len(s['nodes'])}" for s in stages))
