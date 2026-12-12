import pathlib, py_compile, re, shutil, sys
root = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
# part 1: a stage without results must not crash the figure step
w = root / "ai_scientist" / "perform_icbinb_writeup.py"
if w.exists():
    wt = w.read_text(); old = "for key in exp_summaries[stage_name].keys():"
    if "(exp_summaries[stage_name] or {}).keys()" in wt: print("[ok-already] perform_icbinb_writeup.py skips empty stages")
    elif wt.count(old) >= 1:
        bw = w.with_name(w.name + ".before_stopguard")
        if not bw.exists(): shutil.copy2(w, bw)
        w.write_text(wt.replace(old, "for key in (exp_summaries[stage_name] or {}).keys():")); py_compile.compile(str(w), doraise=True)
        print("[edit] perform_icbinb_writeup.py: stages without results are skipped instead of crashing")
    else: print("[WARN] perform_icbinb_writeup.py: line not found (not changed)")
# part 2: no results at all -> stop cleanly before figures / paper
p = root / "launch_scientist_bfts.py"; t = p.read_text()
if "_NO_RESULTS_GUARD" in t: print("[ok-already] launch_scientist_bfts.py stops when the experiments produced nothing"); sys.exit(0)
ms = list(re.finditer(r"(?m)^([ \t]*)aggregate_plots\(base_folder=idea_dir", t))
if len(ms) != 1: sys.exit(f"[FAIL] aggregate_plots(base_folder=idea_dir found {len(ms)}x (expected 1); not changed")
ind = ms[0].group(1)
guard = (f"{ind}# _NO_RESULTS_GUARD: stop cleanly (no figures, no paper) if no experiment stage produced a working result\n"
         f"{ind}import glob as _glob, json as _json, os as _os\n"
         f"{ind}_sums = []\n"
         f"{ind}for _f in _glob.glob(_os.path.join(idea_dir, 'logs', '0-run', '*_summary.json')):\n"
         f"{ind}    try:\n{ind}        _sums.append(_json.load(open(_f)))\n{ind}    except Exception:\n{ind}        pass\n"
         f"{ind}if not any(_sums):\n"
         f"{ind}    print('STOPPED: no experiment stage produced a working result, so no figures or paper were made. '\n"
         f"{ind}          'See the stage journals in ' + _os.path.join(idea_dir, 'logs', '0-run'))\n"
         f"{ind}    raise SystemExit(1)\n")
b = p.with_name(p.name + ".before_stopguard")
if not b.exists(): shutil.copy2(p, b)
t = t[:ms[0].start()] + guard + t[ms[0].start():]
p.write_text(t); py_compile.compile(str(p), doraise=True); print("[edit] launch_scientist_bfts.py: stops cleanly when the experiments produced nothing")
