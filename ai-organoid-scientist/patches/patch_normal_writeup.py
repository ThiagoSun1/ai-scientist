#!/usr/bin/env python3
"""Fix the 8-10 page writeup call: perform_writeup() has no citations_text argument (it gathers citations itself). Idempotent.
    python patch_normal_writeup.py /path/to/work/AI-Scientist-v2          Backups: <file>.before_normalwriteup
"""
import pathlib, py_compile, re, shutil, sys
root = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
pat = re.compile(r"(page_limit=10,\s*)citations_text=citations_text,")
for name in ("finish_run.py", "launch_scientist_bfts.py"):
    p = root / name
    if not p.exists():
        print(f"[skip] {name}: not found"); continue
    t = p.read_text()
    n, k = pat.subn(r"\1num_cite_rounds=args.num_cite_rounds,", t)
    if k == 0:
        print(f"[ok-already or WARN] {name}: the 'page_limit=10, citations_text=...' call was not found"); continue
    compile(n, str(p), "exec")
    b = p.with_name(p.name + ".before_normalwriteup")
    if not b.exists(): shutil.copy2(p, b)
    p.write_text(n); py_compile.compile(str(p), doraise=True)
    print(f"[edit] {name}: normal writeup now passes num_cite_rounds instead of citations_text ({k} place)")
print("done")
