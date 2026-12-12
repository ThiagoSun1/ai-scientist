#!/usr/bin/env python3
"""Fix: ValueError: too many values to unpack (expected 4) in overall_summarize."""
import pathlib, shutil, sys

root = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
p = root / "ai_scientist/treesearch/log_summarization.py"
t = p.read_text()
if "_SUMMARIZE_FIX_PATCH" in t:
    print("[skip] already applied")
    sys.exit(0)

old1 = '''        stage_name, journal = stage_tuple
        annotate_history(journal, cfg=cfg)
        if idx in [1, 2]:'''
new1 = '''        stage_name, journal = stage_tuple
        # _SUMMARIZE_FIX_PATCH: derive the main-stage index from the name
        # ("4_ablation_..._2_x" -> 3) instead of trusting list position.
        idx = int(stage_name.split("_")[0]) - 1
        annotate_history(journal, cfg=cfg)
        if idx in [1, 2]:'''
old2 = '''        draft_summary, baseline_summary, research_summary, ablation_summary = results

    return draft_summary, baseline_summary, research_summary, ablation_summary
'''
new2 = '''        _names = [n for n, _ in list(journals)]

    by_main = {}
    for _n, _res in zip(_names, results):
        by_main.setdefault(int(_n.split("_")[0]) - 1, []).append(_res)

    def _last(i):
        vals = [v for v in by_main.get(i, []) if v is not None]
        return vals[-1] if vals else None

    draft_summary = _last(0)
    baseline_summary = _last(1)
    research_summary = _last(2)
    ablation_summary = [
        x for v in by_main.get(3, []) if v for x in (v if isinstance(v, list) else [v])
    ]

    return draft_summary, baseline_summary, research_summary, ablation_summary
'''
for o in (old1, old2):
    if t.count(o) != 1:
        sys.exit(f"[FAIL] anchor not found exactly once:\n{o[:80]}")
t = t.replace(old1, new1).replace(old2, new2)
try:
    compile(t, str(p), "exec")
except SyntaxError as e:
    sys.exit(f"[FAIL] would not compile: {e}; file unchanged")
shutil.copy2(p, p.with_name(p.name + ".before_summarize_fix"))
p.write_text(t)
print("[ok] log_summarization.py patched; syntax OK")
