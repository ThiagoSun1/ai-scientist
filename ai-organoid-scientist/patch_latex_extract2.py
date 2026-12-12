#!/usr/bin/env python3
"""Second part of the LaTeX-extraction fix: also patch the multi-line re.search(...) calls (the reflection step). Idempotent.
Needs patch_latex_extract.py to have been applied first.   python patch_latex_extract2.py /path/to/work/AI-Scientist-v2
Backup: perform_writeup.py.before_latexextract2
"""
import pathlib, re, shutil, sys
root = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
p = root / "ai_scientist" / "perform_writeup.py"
t = p.read_text()
if "_LATEX_EXTRACT_PATCH" not in t:
    sys.exit("[FAIL] run patch_latex_extract.py first (the helper function is missing); nothing changed")
pat = re.compile(r're\.search\(\s*r"```latex\(\.\*\?\)```",\s*([A-Za-z_][A-Za-z_0-9\.]*),\s*re\.DOTALL\s*\)')
n, k = pat.subn(r"_latex_match(\1)", t)
left = len(re.findall(r'```latex\(\.\*\?\)```', n))
if k == 0:
    print(f"[ok-already] no old-style extraction calls left (remaining raw patterns: {left})"); sys.exit(0)
compile(n, str(p), "exec")
shutil.copy2(p, p.with_name(p.name + ".before_latexextract2"))
p.write_text(n)
print(f"[edit] perform_writeup.py: {k} more extraction call(s) patched (multi-line form); raw old-style patterns left: {left}")
