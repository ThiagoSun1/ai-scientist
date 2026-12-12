#!/usr/bin/env python3
"""Install the science reviewer for the experiment stages. Idempotent. Backups: <file>.before_sciencereview
    python patch_science_review.py /path/to/work/AI-Scientist-v2      (science_review.py must be next to this script)
1. copies science_review.py to ai_scientist/treesearch/science_review.py
2. agent_manager.py: stage / sub-stage completion goes through the science reviewer (see science_review.py)
3. parallel_agent.py: the feedback the next attempt sees is labelled 'Feedback about execution time and science review'
4. writes <repo>/science_review.json with the settings (only if it does not exist yet)
Switch off for one run:  export AIS_SCIENCE_REVIEW=0      or set "enabled": false in science_review.json
"""
import json, pathlib, py_compile, shutil, sys

root = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
here = pathlib.Path(__file__).resolve().parent
tdir = root / "ai_scientist" / "treesearch"
ok = True


def put(p, new):
    b = p.with_name(p.name + ".before_sciencereview")
    if not b.exists():
        shutil.copy2(p, b)
    p.write_text(new)
    py_compile.compile(str(p), doraise=True)


src, dst = here / "science_review.py", tdir / "science_review.py"
if not src.exists() and not dst.exists():
    sys.exit("[FAIL] science_review.py not found next to this script; nothing changed")
if src.exists() and (not dst.exists() or dst.read_text() != src.read_text()):
    shutil.copy2(src, dst); py_compile.compile(str(dst), doraise=True); print("[edit] ai_scientist/treesearch/science_review.py installed")
else:
    print("[ok-already] ai_scientist/treesearch/science_review.py")

p = tdir / "agent_manager.py"; t = p.read_text()
if "_SCIENCE_REVIEW_PATCH" in t:
    print("[ok-already] agent_manager.py")
elif "class AgentManager" not in t or "def _check_stage_completion" not in t or "from .backend import query, FunctionSpec" not in t:
    ok = False; print("[FAIL] agent_manager.py: AgentManager / _check_stage_completion / backend import not found; not changed")
else:
    t = t.rstrip("\n") + ("\n\n\n# _SCIENCE_REVIEW_PATCH: independent scientific review before a stage may finish\n"
                          "try:\n    from .science_review import install as _sr_install\n"
                          "    _sr_install(AgentManager, query, FunctionSpec)\n"
                          "except Exception as _e:\n    print('science review not installed:', _e)\n")
    put(p, t); print("[edit] agent_manager.py: stages pass through the science reviewer")

p = tdir / "parallel_agent.py"; t = p.read_text()
old, new = '"Feedback about execution time":', '"Feedback about execution time and science review":'
if new in t:
    print("[ok-already] parallel_agent.py")
elif t.count(old) < 1:
    print("[WARN] parallel_agent.py: feedback label not found (reviews still reach the next attempt, just unlabelled)")
else:
    n = t.count(old); put(p, t.replace(old, new)); print(f"[edit] parallel_agent.py: feedback label updated ({n}x)")

cfg = root / "science_review.json"
if cfg.exists():
    print("[ok-already] science_review.json (kept as is)")
else:
    json.dump({"enabled": True, "model": "ollama/ais-review", "temp": 0.3, "max_extra_attempts": 3, "stages": [1, 2, 3, 4],
               "extra_checklist": [
                   "Organoid hepatocyte-like cells are compared with tissue hepatocytes (and organoid cholangiocytes with tissue "
                   "cholangiocytes), not all organoid epithelial cells with tissue hepatocytes.",
                   "Correlation results are reported per source study / per donor (using the dataset or donor columns in the "
                   "files) and with one study held out at a time, not only on pooled cells."]},
              open(cfg, "w"), indent=1)
    print("[edit] science_review.json written (edit it to change the reviewer, budget or checklist)")
print("done" if ok else "done WITH FAILURES")
