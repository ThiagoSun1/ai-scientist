#!/usr/bin/env python3
"""Budget + timeout fixes. Idempotent. Backups: <file>.before_budget
    python fix_budget.py [--s2 4 --s3 5 --s4 4]
"""
import argparse, glob, pathlib, py_compile, re, shutil, sys
ap = argparse.ArgumentParser()
ap.add_argument("--root", default="/path/to/work/AI-Scientist-v2")
ap.add_argument("--s1", type=int, default=8)
ap.add_argument("--s2", type=int, default=4)
ap.add_argument("--s3", type=int, default=5)
ap.add_argument("--s4", type=int, default=4)
ap.add_argument("--exec-timeout", type=int, default=1800)
a = ap.parse_args()
root = pathlib.Path(a.root)

def backup(p):
    b = p.with_name(p.name + ".before_budget")
    if not b.exists():
        shutil.copy2(p, b)

# 1. manager waits longer than the experiment's own time limit
pa = root / "ai_scientist/treesearch/parallel_agent.py"
t = pa.read_text()
old, new = "future.result(timeout=self.timeout)", "future.result(timeout=self.timeout + 1800)"
if new in t:
    print("[skip] parallel_agent.py: already patched")
else:
    n = t.count(old)
    if n == 0:
        sys.exit("[FAIL] parallel_agent.py: 'future.result(timeout=self.timeout)' not found; nothing changed")
    backup(pa); pa.write_text(t.replace(old, new)); py_compile.compile(str(pa), doraise=True)
    print(f"[ok]   parallel_agent.py: {n} wait(s) now allow 30 extra minutes (timeout no longer crashes the run)")

# 2. scope rule in the stage goals
am = root / "ai_scientist/treesearch/agent_manager.py"
t = am.read_text()
if "_SCOPE_PATCH" in t:
    print("[skip] agent_manager.py: scope rule already added")
else:
    i = t.find("def _apply_sc_goals")
    if i < 0:
        sys.exit("[FAIL] agent_manager.py has no _apply_sc_goals (run add_sc_mode.py first)")
    j = t.find("\n    def ", i + 10)
    region = t[i:j if j > 0 else len(t)]
    anchor = '            self.main_stage_goals[k] = text.replace("{", "(").replace("}", ")")'
    if region.count(anchor) != 1:
        sys.exit(f"[FAIL] anchor found {region.count(anchor)}x in _apply_sc_goals (expected 1); nothing changed")
    scope = ("SCOPE - KEEP IT SMALL (this overrides any long checklist above): a stage counts as COMPLETE once its code runs, "
             "prints the number of cells and genes used, evaluates on held-out datasets or donors with at least 3 seeds, includes "
             "one runnable baseline, and saves one clear figure computed from real results. Per-dataset breakdowns for every dataset, "
             "pathway enrichment, drug-screening claims, per-assay breakdowns and the bulk GEO datasets are OPTIONAL extras and are never "
             "required for completion. Do not claim anything in the paper that was not computed. Choose ONE well-defined comparison and do "
             "it cleanly; each experiment must run in under 20 minutes (subsample cells if needed and say so).")
    assert '"' not in scope
    ins = ('            text = text.replace("Extend the experiment to ALL datasets listed below", '
           '"If time allows, extend the experiment to more of the datasets listed below")\n'
           f'            text = text + "\\n" + "{scope}"  # _SCOPE_PATCH\n')
    region2 = region.replace(anchor, ins + anchor)
    t2 = t[:i] + region2 + (t[j:] if j > 0 else "")
    try:
        compile(t2, str(am), "exec")
    except SyntaxError as e:
        sys.exit(f"[FAIL] agent_manager.py would not compile ({e}); nothing changed")
    backup(am); am.write_text(t2)
    print("[ok]   agent_manager.py: scope rule added to every stage's goals")

# 3. configs (repo copy and the run folder's copy used by --resume_dir)
files = [root / "bfts_config.yaml"] + [pathlib.Path(p) for p in glob.glob(str(root / "experiments/*/bfts_config.yaml"))]
caps = {1: a.s1, 2: a.s2, 3: a.s3, 4: a.s4}
for f in files:
    t = f.read_text()
    t2 = re.sub(r"stage(\d)_max_iters:\s*\d+", lambda m: f"stage{m.group(1)}_max_iters: {caps[int(m.group(1))]}", t)
    t2 = re.sub(r"^(\s*)timeout:\s*3600\s*$", rf"\1timeout: {a.exec_timeout}", t2, count=1, flags=re.M)
    if t2 == t:
        print(f"[skip] {f}: already set")
    else:
        backup(f); f.write_text(t2); print(f"[ok]   {f}: stages {caps}, exec timeout {a.exec_timeout}s")
print("done")
