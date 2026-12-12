#!/usr/bin/env python3
"""Finish the setup for the next run. Idempotent. Backups: <file>.before_finalize
    python finalize_setup.py /path/to/work/AI-Scientist-v2
1. Retires the old set_models.py (it would point ais-general back at qwen3.8); switch_to_qwen4.sh is the model setup now.
2. preflight.py exits with an error when a check fails.
3. run_all_organoid.sh: checks ais-review too, and runs the preflight before generating ideas.
4. Topic file: adds rigor requirements for new ideas.
"""
import pathlib, shutil, sys

root = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
def put(p, new):
    b = p.with_name(p.name + ".before_finalize")
    if not b.exists(): shutil.copy2(p, b)
    p.write_text(new)

sm = root / "set_models.py"
if sm.exists():
    sm.rename(root / "set_models.py.OLD_do_not_run"); print("[edit] set_models.py renamed to set_models.py.OLD_do_not_run (use switch_to_qwen4.sh)")
else:
    print("[ok-already] set_models.py retired")

pf = root / "preflight.py"
if pf.exists():
    t = pf.read_text()
    if "sys.exit(1 if bad else 0)" in t: print("[ok-already] preflight.py: exits with an error on problems")
    else:
        put(pf, t.rstrip("\n") + "\nsys.exit(1 if bad else 0)\n"); print("[edit] preflight.py: exits with an error on problems")

ra = root / "run_all_organoid.sh"
if ra.exists():
    t = ra.read_text(); n = t
    if 'grep -q "^ais-review"' not in n:
        a = 'ollama list | grep -q "^ais-general" || die "ais-general tag missing (run: python set_models.py --apply)"\n'
        b = 'ollama list | grep -q "^ais-general" || die "ais-general tag missing (run: bash switch_to_qwen4.sh)"\nollama list | grep -q "^ais-review" || die "ais-review tag missing (run: bash switch_to_qwen4.sh)"\n'
        n = n.replace(a, b) if a in n else n
    if "preflight.py" not in n:
        anchor = 'say "6/7 generate ideas and pick one"'
        if n.count(anchor) == 1:
            n = n.replace(anchor, 'say "5b/7 preflight (tools, models, long prompt, vision)"\npython preflight.py || die "preflight reported problems"\n\n' + anchor)
    if n != t: put(ra, n); print("[edit] run_all_organoid.sh: checks ais-review, runs preflight before the ideas")
    else: print("[ok-already or WARN] run_all_organoid.sh: nothing changed")

tp = root / "ai_scientist/ideas/liver_organoid.md"
MARK = "RIGOR REQUIREMENTS FOR THE PROPOSAL"
if tp.exists():
    t = tp.read_text()
    if MARK in t: print("[ok-already] topic file: rigor requirements")
    elif "<!-- CONSTRAINTS-END -->" not in t: print("[WARN] topic file has no CONSTRAINTS block; not changed")
    else:
        add = (MARK + "\n- State the evaluation unit: held-out datasets (dataset_id) or held-out donors, never random cells, and include a null model "
               "(shuffled labels or shuffled genes) so every score can be compared with chance.\n- Avoid metrics that are guaranteed by their own definition "
               "(for example a score that is just the cumulative distribution of the quantity it measures). Say what result would count as failure.\n"
               "- Compare like with like: use specific cell-type labels (level_1, level_2, author_cell_type) and say how organoid and tissue labels are matched; "
               "do not compare a generic epithelial cell label with hepatocytes.\n- Do not state cell, gene or donor counts in the idea; the experiment code will compute them.\n"
               "- Everything must be answerable with the listed files and the small libraries available.\n\n")
        put(tp, t.replace("<!-- CONSTRAINTS-END -->", add + "<!-- CONSTRAINTS-END -->")); print("[edit] topic file: rigor requirements added")
print("done")
