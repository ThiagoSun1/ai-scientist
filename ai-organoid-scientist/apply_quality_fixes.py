#!/usr/bin/env python3
"""Quality fixes. Idempotent. Backups: <file>.before_quality
    python apply_quality_fixes.py /path/to/work/AI-Scientist-v2
1. Paper length: the 8-page format with a 10-page limit (finish_run.py, launch_scientist_bfts.py, run_organoid.sh, resume_organoid.sh).
2. agent_manager.py: replaces the "keep it small" scope rule with a rigor rule (per-dataset results, held-out data, 3 seeds, a shuffled null,
   specific cell-type labels, counts computed from data and never typed by hand).
3. perform_plotting.py: saves everything the plotting script prints to aggregator_output.txt (for later number checks).
4. run_all_organoid.sh: the automatic idea pick now rewards held-out/null/per-dataset designs and penalizes drug/clinical/spatial ideas.
"""
import pathlib, re, shutil, sys, py_compile

root = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()

def put(p, new):
    b = p.with_name(p.name + ".before_quality")
    if not b.exists():
        shutil.copy2(p, b)
    p.write_text(new)

# 1. paper length / format
for name in ("finish_run.py", "launch_scientist_bfts.py"):
    p = root / name
    if not p.exists():
        print(f"[skip] {name}: not found"); continue
    t = p.read_text(); n = t.replace("page_limit=8", "page_limit=10")
    if name == "finish_run.py":
        n = n.replace('"--writeup-type", default="icbinb"', '"--writeup-type", default="normal"')
    if n == t:
        print(f"[ok-already] {name}: 10-page limit"); continue
    put(p, n); py_compile.compile(str(p), doraise=True); print(f"[edit] {name}: page limit 10" + (", default writeup type normal" if name == "finish_run.py" else ""))
for name in ("run_organoid.sh", "resume_organoid.sh"):
    p = root / name
    if not p.exists():
        print(f"[skip] {name}: not found"); continue
    t = p.read_text()
    if "--writeup-type" in t:
        print(f"[ok-already] {name}: writeup type set"); continue
    n = t.replace("--num_cite_rounds 5 --writeup-retries 3", "--num_cite_rounds 5 --writeup-retries 3 --writeup-type normal")
    if n == t:
        print(f"[WARN] {name}: could not find '--num_cite_rounds 5 --writeup-retries 3'; add '--writeup-type normal' by hand"); continue
    put(p, n); print(f"[edit] {name}: --writeup-type normal")

# 2. rigor rule in the stage goals
am = root / "ai_scientist/treesearch/agent_manager.py"
RIGOR = ("SCOPE AND RIGOR (this overrides any long checklist above): a stage counts as COMPLETE only when its code runs, prints the number of "
         "cells and genes actually used (computed from the data, never typed by hand), and reports the main result separately for each "
         "dataset_id (at least 3 organoid datasets and 3 tissue studies), evaluated on held-out datasets or donors with at least 3 seeds, "
         "with one runnable baseline and a shuffled-label or shuffled-gene null model so every score can be compared with chance. Use the most "
         "specific cell-type label available (for example level_1, level_2 or author_cell_type) instead of the generic label epithelial cell "
         "when comparing organoid with tissue, and say which labels were used. Pathway enrichment, drug-screening claims and the bulk GEO "
         "datasets are optional. Do not claim anything in the paper that was not computed. Each experiment must run in under 20 minutes "
         "(subsample cells if needed and say so).")
assert '"' not in RIGOR and "{" not in RIGOR
if not am.exists():
    print("[skip] agent_manager.py not found")
else:
    t = am.read_text()
    if "_RIGOR_PATCH" in t:
        print("[ok-already] agent_manager.py: rigor rule")
    else:
        pat = re.compile(r'(text = text \+ "\\n" \+ ")([^"\n]*)("  # _SCOPE_PATCH)')
        if len(pat.findall(t)) != 1:
            print(f"[WARN] agent_manager.py: scope line found {len(pat.findall(t))}x (expected 1); not changed (run fix_budget.py first?)")
        else:
            n = pat.sub(lambda m: m.group(1) + RIGOR + m.group(3) + " _RIGOR_PATCH", t)
            try:
                compile(n, str(am), "exec")
            except SyntaxError as e:
                sys.exit(f"[FAIL] agent_manager.py would not compile ({e}); nothing changed")
            put(am, n); print("[edit] agent_manager.py: rigor rule replaces the 'keep it small' rule")

# 3. save the plotting script's printed output
pp = root / "ai_scientist/perform_plotting.py"
if pp.exists():
    t = pp.read_text()
    if "_AGG_OUTPUT_PATCH" in t:
        print("[ok-already] perform_plotting.py: output saved")
    elif t.count("\n    return aggregator_out\n") != 1:
        print(f"[WARN] perform_plotting.py: 'return aggregator_out' found {t.count(chr(10) + '    return aggregator_out' + chr(10))}x; not changed")
    else:
        add = ('\n    try:  # _AGG_OUTPUT_PATCH\n        with open(os.path.join(base_folder, "aggregator_output.txt"), "a") as _f:\n'
               '            _f.write("===== " + str(script_name) + " run =====\\n" + str(aggregator_out) + "\\n")\n    except Exception:\n        pass\n    return aggregator_out\n')
        n = t.replace("\n    return aggregator_out\n", add)
        compile(n, str(pp), "exec"); put(pp, n); print("[edit] perform_plotting.py: plotting output saved to aggregator_output.txt")

# 4. idea pick on rigor
ra = root / "run_all_organoid.sh"
if ra.exists():
    t = ra.read_text()
    if "leave-one" in t:
        print("[ok-already] run_all_organoid.sh: idea pick")
    else:
        a = re.compile(r"^terms = \[.*\]$", re.M); b = re.compile(r"^scored = \[.*\]$", re.M)
        if len(a.findall(t)) != 1 or len(b.findall(t)) != 1:
            print("[WARN] run_all_organoid.sh: idea-pick lines not found; not changed")
        else:
            n = a.sub('terms = ["held-out", "leave-one", "hold out", "null", "permut", "shuffl", "per-dataset", "per-donor", "cross-dataset", "calibrat", "baseline", "donor", "dataset"]\nbad = ["drug", "clinical", "patient", "trajector", "pseudotime", "perturb", "spatial"]', t, count=1)
            n = b.sub('scored = [(sum(json.dumps(d).lower().count(w) for w in terms) - 2 * sum(json.dumps(d).lower().count(w) for w in bad), i) for i, d in enumerate(ideas)]', n, count=1)
            put(ra, n); print("[edit] run_all_organoid.sh: idea pick rewards held-out/null/per-dataset designs")
print("done")
