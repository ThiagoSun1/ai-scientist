#!/usr/bin/env python3
"""Add the 'Made by' box to tree pages of runs made BEFORE patch_made_by.py (new runs get it automatically).
Clicking any node then shows the model that made it. Removes the older add_model_labels.py boxes. Idempotent.
    python backfill_made_by.py <page.html> [more pages] [--coder qwen3-coder-next] [--checker "Qwen3.8 27B"]
Defaults = the 2026-12-02 organoid run: every node was written by qwen3-coder-next (Ollama tag ais-coder), and results /
plots were checked by Qwen3.8 27B (tag ais-general until 2026-12-05 15:38); all stages ran 2026-12-02 to 2026-12-03.
Review tree pages are skipped: rebuild them with build_review_tree.py, which labels every version itself.
"""
import argparse, os, re, sys
sys.path.insert(0, os.getcwd()); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try:
    from ai_scientist.model_names import inject_made_by_js
except ImportError:
    from model_names import inject_made_by_js

ap = argparse.ArgumentParser()
ap.add_argument("pages", nargs="+")
ap.add_argument("--coder", default="qwen3-coder-next")
ap.add_argument("--coder-tag", default="ollama/ais-coder")
ap.add_argument("--checker", default="Qwen3.8 27B")
ap.add_argument("--when", default="experiments ran 2026-12-02 to 2026-12-03")
a = ap.parse_args()

entry = {"model": a.coder, "tag": a.coder_tag, "what": "wrote this node's plan and code",
         "also": [f"results checked by {a.checker} and plots analysed by the same model"], "when": a.when}
for p in a.pages:
    t = open(p, encoding="utf-8", errors="replace").read()
    if "Paper review loop" in t:
        print(f"[skip] {p}: review tree page (rebuild it with build_review_tree.py)"); continue
    t = re.sub(r"<!-- MODEL_LABELS_START -->.*?<!-- MODEL_LABELS_END -->", "", t, flags=re.S)
    try:
        t = inject_made_by_js(t, default={"*": entry})
    except ValueError as e:
        print(f"[skip] {p}: {e}"); continue
    open(p, "w", encoding="utf-8").write(t)
    print(f"[ok] {p}: clicking a node shows 'Made by: {a.coder}'")
