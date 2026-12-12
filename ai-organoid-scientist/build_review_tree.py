#!/usr/bin/env python3
"""Build the interactive TREE page for the review-and-fix loop: the same page type as the experiment trees, with different content.
Each dot is one version of the paper (dot 0 = the paper as first written; every attempt is built from the best version before it, so
discarded attempts branch off). Two tabs: 'Paper review' (text reviews, scores, the LaTeX) and 'Figure review' (per-figure comments).
    python build_review_tree.py <run folder> --base <a tree page, e.g. the run's logs/0-run/unified_tree_viz.html> [--out <folder>] [--inline-libs]
Reads <run>/review_rounds/ (written by review_fix_loop.py). Output: <out>/review_tree.html   (default <run>/review_rounds/review_tree/)
"""
import argparse, glob, json, os, re, urllib.request
ap = argparse.ArgumentParser(); ap.add_argument("run"); ap.add_argument("--base", required=True); ap.add_argument("--out", default=None)
ap.add_argument("--inline-libs", action="store_true", help="download the cdnjs libraries and build them into the page (needs internet)")
ap.add_argument("--writer", default="ollama/ais-general", help="only used for attempts recorded before models were saved automatically")
ap.add_argument("--reviewer", default="gemini-4-hydrogen", help="only used for attempts recorded before models were saved automatically")
ap.add_argument("--coder", default="ollama/ais-coder", help="only used for attempts recorded before models were saved automatically")
ap.add_argument("--pipeline-writer", default="ollama/ais-general", help="tag the pipeline write-up step used (for estimating who wrote version 0)")
ap.add_argument("--baseline-writer", default=None, help="model that wrote the first version (default: <run>/models_used.json, else estimated from the PDF date)")
a = ap.parse_args()
import sys, time; sys.path.insert(0, os.getcwd())
try:
    from ai_scientist.model_names import resolve_at, inject_made_by_js
except ImportError:
    from model_names import resolve_at, inject_made_by_js
rr = os.path.join(a.run, "review_rounds"); out = a.out or os.path.join(rr, "review_tree"); os.makedirs(out, exist_ok=True)
rd = lambda p: json.load(open(p)) if os.path.exists(p) else None
rt = lambda p: open(p, encoding="utf-8", errors="replace").read() if os.path.exists(p) else ""

# ---- find the versions: baseline + attempts
folders = {0: next((d for d in (os.path.join(rr, "round_0_baseline"), os.path.join(rr, "round_0")) if os.path.isdir(d)), None)}
for d in sorted(glob.glob(os.path.join(rr, "attempt_*"))): folders[int(d.rsplit("_", 1)[1])] = d
if len(folders) == 1:   # older loop: round_1, round_2 ...
    for d in sorted(glob.glob(os.path.join(rr, "round_[1-9]*"))): folders[int(re.search(r"round_(\d+)", d).group(1))] = d
summ = rd(os.path.join(rr, "summary.json")) or {}
hist = {h["attempt"]: h for h in summ.get("history", []) if "attempt" in h}
attempts = sorted(set(folders) | set(hist))
if 0 not in attempts or folders.get(0) is None: raise SystemExit(f"no baseline review found in {rr}")
idx = {k: i for i, k in enumerate(attempts)}

# ---- who is whose parent: every attempt is built from the best (= last kept) version before it
parent, best = {}, 0
for k in attempts:
    if k == 0: continue
    h = hist.get(k)
    if h is None:          # older loop without a summary: assume each round builds on the one before
        parent[k] = k - 1 if (k - 1) in idx else best; best = k
    else:
        parent[k] = best
        if h.get("kept"): best = k
bestk = best

def reviews(k):
    d = folders.get(k)
    return (rd(os.path.join(d, "review_text.json")) if d else None, rd(os.path.join(d, "review_img_cap_ref.json")) if d else None, rt(os.path.join(d, "template.tex")) if d else "")
cache = {k: reviews(k) for k in attempts}
def mtime(k):
    d = folders.get(k)
    if not d: return None
    fs = [os.path.join(d, f) for f in ("review_text.json", "template.tex")]
    return max([os.path.getmtime(f) for f in fs if os.path.exists(f)] + [os.path.getmtime(d)])
def text_issues(r):
    out = []
    for key in ("Weaknesses", "Limitations", "Questions"):
        v = (r or {}).get(key) or []
        out += [f"[{key}] {x}" for x in (v if isinstance(v, list) else [v])]
    return out
def fig_issues(img):
    plot, cap = [], []
    for f, d in (img or {}).items():
        if isinstance(d, dict):
            if d.get("Img_review"): plot.append(f"{f}: {d['Img_review']}")
            for kk in ("Caption_review", "Figrefs_review"):
                if d.get(kk): cap.append(f"[{f} {kk}] {d[kk]}")
    return plot, cap
def made_by(k):
    h = hist.get(k) or {}; d = folders.get(k); when = mtime(k)
    stamp = h.get("when") or (time.strftime("%Y-%m-%d %H:%M", time.localtime(when)) if when else None)
    mods = h.get("models") or {}
    rev = mods.get("reviewer") or resolve_at(a.reviewer, when)
    if k == 0:
        w, how = a.baseline_writer, None
        mu = os.path.join(a.run, "models_used.json")
        if not w and os.path.exists(mu):
            try: w = json.load(open(mu))[-1]["roles"]["writeup"]["model"]; how = "from models_used.json"
            except Exception: w = None
        if not w:
            pdf = (hist.get(0) or {}).get("pdf")
            pt = os.path.getmtime(pdf) if pdf and os.path.exists(pdf) else None
            w = resolve_at(a.pipeline_writer, pt); how = "estimated from the date of the first PDF"
            if pt: stamp = time.strftime("%Y-%m-%d %H:%M", time.localtime(pt))
        what = "wrote the first version of the paper (pipeline write-up step)" + (f"; {how}" if how else "")
        return {"model": w, "what": what, "also": [f"reviewed by {rev}"], "when": stamp}
    w = mods.get("writer") or resolve_at(a.writer, when); c = mods.get("coder") or resolve_at(a.coder, when)
    what = "revised the paper in response to the review" if not h.get("note") else f"tried to revise the paper; no new version ({h.get('note')})"
    extra = "" if mods else " (models estimated from the date; this attempt was made before models were recorded)"
    return {"model": w, "what": what + extra, "also": [f"figures redrawn by {c} when needed", f"reviewed by {rev}"], "when": stamp,
            "tag": (mods.get("tags") or {}).get("writer")}
SCORES = [("Overall", "Reviewer's overall score (1 to 10)"), ("Soundness", "1 to 4"), ("Presentation", "1 to 4"), ("Contribution", "1 to 4"), ("Originality", "1 to 4"), ("Quality", "1 to 4"), ("Clarity", "1 to 4"), ("Significance", "1 to 4"), ("Confidence", "Reviewer's confidence (1 to 5)")]
def metrics(r):
    if not r: return None
    names = [{"metric_name": n, "description": d, "lower_is_better": False, "data": [{"dataset_name": "this version of the paper", "final_value": float(r[n]), "best_value": float(r[n])}]}
             for n, d in SCORES if isinstance(r.get(n), (int, float))]
    return {"metric_names": names} if names else None

# ---- layout: depth = number of steps from version 0
depth = {0: 0}
for k in attempts[1:]: depth[k] = depth[parent[k]] + 1
maxd = max(depth.values()); levels = {}
for k in attempts: levels.setdefault(depth[k], []).append(k)
layout = [None] * len(attempts)
for dd, ks in levels.items():
    for j, k in enumerate(ks): layout[idx[k]] = [0.5 if len(ks) == 1 else j / (len(ks) - 1), (dd / maxd) if maxd else 0.0]
edges = [[idx[parent[k]], idx[k]] for k in attempts[1:]]

def tab(which):
    T = {key: [] for key in ("plan", "code", "term_out", "analysis", "exc_type", "exc_info", "exc_stack", "metrics", "is_best_node", "plots", "plot_paths", "plot_analyses",
                             "vlm_feedback_summary", "exec_time", "exec_time_feedback", "datasets_successfully_tested", "plot_code", "plot_plan", "ablation_name", "hyperparam_name", "is_seed_node", "is_seed_agg_node")}
    prev_t = None
    for k in attempts:
        r, img, tex = cache[k]; h = hist.get(k) or {}; note = h.get("note"); t = mtime(k)
        dur = round(t - prev_t, 1) if (t and prev_t and t > prev_t) else None
        if t: prev_t = t
        pr, pimg, _ = cache[parent[k]] if k else (None, None, "")
        pplot, pcap = fig_issues(pimg)
        if k == 0: plan, plot_plan = "Version 0: the paper as the pipeline first wrote it. No changes have been made yet.", ""
        else:
            plan = ("Comments from the reviewer on version " + str(parent[k]) + " that this attempt tried to address (the writer may only rewrite wording, captions and claims; it may not add numbers or results):\n\n" + "\n\n".join(text_issues(pr)))
            plot_plan = "FIGURE comments sent to the plotting model:\n" + "\n".join(pplot) + "\n\nCAPTION / REFERENCE comments sent to the writer:\n" + "\n".join(pcap)
        if which == 1: plot_plan = ""
        else: plan = ("Comments on the figures of version " + str(parent[k]) + " that this attempt tried to address:\n\n" + "\n\n".join(pplot + pcap)) if k else "Version 0: figures as the pipeline first made them."
        exc_type, exc_info = "", None
        if note: exc_type, exc_info = "No new version", {"args": [str(note)]}
        sc = (r or {}).get("Overall"); bsc = (cache[bestk][0] or {}).get("Overall")
        if k == 0: fb = "Starting point."
        elif note: fb = f"This attempt produced no new version: {note}."
        elif h.get("kept"): fb = f"Kept as the new best version (Overall score {sc})."
        else: fb = f"Discarded: Overall score {sc} was not better than the best so far." if sc is not None else "Discarded."
        if k == bestk and k: fb += " This is the final (best) version."
        T["plan"].append(plan); T["plot_plan"].append(plot_plan); T["exc_type"].append(exc_type); T["exc_info"].append(exc_info); T["exc_stack"].append([])
        T["exec_time"].append(dur if dur is not None else ""); T["exec_time_feedback"].append(fb); T["is_best_node"].append(k == bestk)
        for kk in ("term_out", "analysis", "plots", "plot_paths", "plot_code", "ablation_name", "hyperparam_name"): T[kk].append([] if kk in ("plots", "plot_paths") else "")
        T["is_seed_node"].append(False); T["is_seed_agg_node"].append(False)
        if which == 1:
            T["code"].append(tex); T["metrics"].append(metrics(r) if r else None)
            T["vlm_feedback_summary"].append(("Decision: " + str((r or {}).get("Decision")) + "\n\n" + str((r or {}).get("Summary") or "")) if r else "")
            T["datasets_successfully_tested"].append([str(x) for x in ((r or {}).get("Strengths") or [])]); T["plot_analyses"].append([])
        else:
            T["code"].append(""); n = len(img or {})
            T["metrics"].append({"metric_names": [{"metric_name": "Figures reviewed", "description": "Number of figures the figure reviewer commented on", "lower_is_better": False, "data": [{"dataset_name": "this version of the paper", "final_value": float(n), "best_value": float(n)}]}]} if img else None)
            T["vlm_feedback_summary"].append(f"{n} figure(s) reviewed for picture quality, caption accuracy and in-text references." if img else "")
            T["datasets_successfully_tested"].append([])
            T["plot_analyses"].append([{"plot_path": f"{f}", "analysis": str(d.get("Img_review", "")), "key_findings": [("Caption: " + str(d.get("Caption_review", ""))), ("In-text references: " + str(d.get("Figrefs_review", "")))]} for f, d in (img or {}).items() if isinstance(d, dict)])
    return dict(T, edges=edges, layout=layout, made_by=[made_by(k) for k in attempts])
stages = {"Stage_1": tab(1), "Stage_2": tab(2)}
labels = {"Stage_1": "Paper review", "Stage_2": "Figure review"}

# ---- build the page from an existing tree page (same code, same look)
base = open(a.base, encoding="utf-8", errors="replace").read()
if a.inline_libs:
    fetch = lambda u: urllib.request.urlopen(u, timeout=60).read().decode("utf-8")
    base = re.sub(r'<script[^>]*\ssrc="(https://cdnjs[^"]+)"[^>]*>\s*</script>', lambda m: "<script>" + fetch(m.group(1)).replace("</script", "<\\/script") + "</script>", base)
    base = re.sub(r'<link[^>]*\shref="(https://cdnjs[^"]+\.css)"[^>]*>', lambda m: "<style>" + fetch(m.group(1)) + "</style>", base)
data = {sid: dict(d, log_dir_path=".", current_stage=sid) for sid, d in stages.items()}
blob = json.dumps(data).replace("</", "<\\/")
loader = ("// ---- loader: all review data is built into this page ----\nconst ALL_STAGES = " + blob + ";\nconst START_STAGE = \"Stage_1\";\n"
          "function loadAllStageDataFixed() {\n  for (const [id, d] of Object.entries(ALL_STAGES)) { stageData[id] = d; availableStages.push(id); }\n  updateTabVisibility();\n  selectStage(START_STAGE);\n}\nloadAllStageDataFixed();\n")
assert base.count("loadAllStageData(treeStructData);") == 1, "this base page is not a tree page"
html = base.replace("loadAllStageData(treeStructData);", loader)
html, n_tabs = re.subn(r'(<div class="tabs-container" id="stage-tabs">).*?(</div>)', lambda m: m.group(1) + "".join(f'\n      <button class="tab" data-stage="{s}" onclick="selectStage(\'{s}\')">{labels[s]}</button>' for s in labels) + "\n    " + m.group(2), html, count=1, flags=re.S)
html = re.sub(r"case 'Stage_1': stageDesc = '[^']*'; break;", "case 'Stage_1': stageDesc = 'Paper review loop: each dot is one version of the paper'; break;", html)
html = re.sub(r"case 'Stage_2': stageDesc = '[^']*'; break;", "case 'Stage_2': stageDesc = 'Figure review loop: each dot is one version of the figures'; break;", html)
for old, new in (("Execution Time (in seconds):", "Time this attempt took (seconds, estimated from file times):"), ("Execution Time Feedback:", "Outcome:"), ("VLM Feedback Summary:", "Reviewer's summary:"), ("<h3>Plot Analysis:</h3>", "<h3>Figure review:</h3>"),
                 ("<h3>Datasets Successfully Tested:</h3>", "<h3>Strengths noted by the reviewer:</h3>"), ("Exception Information:", "Problem with this attempt:"), ("<h3>Metrics:</h3>", "<h3>Review scores:</h3>")):
    html = html.replace(old, new)
html = re.sub(r"<!-- MODEL_LABELS_START -->.*?<!-- MODEL_LABELS_END -->", "", html, flags=re.S)
html = inject_made_by_js(html)
p = os.path.join(out, "review_tree.html"); open(p, "w", encoding="utf-8").write(html)
print(f"wrote {p}: {len(attempts)} versions (dots), {len(edges)} links; best version = attempt {bestk}; tabs replaced: {n_tabs}")
