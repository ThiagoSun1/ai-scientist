#!/usr/bin/env python3
"""Live test of the science reviewer on a REAL finished node (nothing is changed in the run).
    python test_science_review.py experiments/<run folder> [--stage 3]
Loads the best node of that stage from logs/0-run/stage_<N>_*/journal.json, sends it to the reviewer model from
science_review.json (default ollama/ais-review) and prints the verdict, score and required fixes.
"""
import argparse, glob, json, os, sys, types
sys.path.insert(0, os.getcwd())
from ai_scientist.treesearch.backend import query, FunctionSpec
from ai_scientist.treesearch import science_review as SR

ap = argparse.ArgumentParser(); ap.add_argument("run"); ap.add_argument("--stage", type=int, default=3); a = ap.parse_args()
d = sorted(glob.glob(os.path.join(a.run, "logs", "0-run", f"stage_{a.stage}_*")))[0]
j = json.load(open(os.path.join(d, "journal.json")))
best = open(os.path.join(d, "best_node_id.txt")).read().strip() if os.path.exists(os.path.join(d, "best_node_id.txt")) else None
nd = next((n for n in j["nodes"] if n.get("id") == best), j["nodes"][-1])
m = nd.get("metric")
node = types.SimpleNamespace(**{k: nd.get(k) for k in ("id", "plan", "code", "_term_out", "analysis", "vlm_feedback_summary", "plot_analyses", "plot_code")},
                             metric=types.SimpleNamespace(value=(m.get("value") if isinstance(m, dict) else m)))
cfgp = os.path.join(d, "config.yaml")
stage = types.SimpleNamespace(name=os.path.basename(d), stage_number=a.stage, goals="(goals of the original run)", max_iterations=0)
mgr = types.SimpleNamespace(_curate_task_desc=lambda st: open(os.path.join(a.run, "idea.md")).read() if os.path.exists(os.path.join(a.run, "idea.md")) else "")
s = SR.settings()
print(f"reviewing node {nd.get('id')} of {stage.name} with {s['model']} ...")
rev = SR.review_node(mgr, stage, node, s, query, FunctionSpec)
print(json.dumps(rev, indent=2))
