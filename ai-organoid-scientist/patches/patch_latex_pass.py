#!/usr/bin/env python3
"""Add a 5th pdflatex pass so cross-references and citations resolve (fixes raw 'fig:baseline' labels). Idempotent.
    python patch_latex_pass.py /path/to/work/AI-Scientist-v2          Backups: <file>.before_latexpass
"""
import pathlib, py_compile, re, shutil, sys

root = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
PL = r'\["pdflatex", "-interaction=nonstopmode", "template\.tex"\],\n'
pat = re.compile(r'(?P<i>[ \t]*)' + PL + r'(?P=i)\["bibtex", "template"\],\n(?P=i)' + PL.replace("\\[", "\\[") + r'(?P=i)' + PL + r'(?!(?P=i)\["pdflatex")')
for name in ("perform_writeup.py", "perform_icbinb_writeup.py"):
    p = root / "ai_scientist" / name
    if not p.exists():
        print(f"[skip] {name}: not found"); continue
    t = p.read_text()
    n, k = pat.subn(lambda m: m.group(0) + m.group("i") + '["pdflatex", "-interaction=nonstopmode", "template.tex"],\n', t)
    if k == 0:
        print(f"[ok-already or WARN] {name}: no 4-command compile sequence found (already patched, or the layout differs)"); continue
    try:
        compile(n, str(p), "exec")
    except SyntaxError as e:
        print(f"[FAIL] {name}: would not compile ({e}); unchanged"); continue
    b = p.with_name(p.name + ".before_latexpass")
    if not b.exists(): shutil.copy2(p, b)
    p.write_text(n); py_compile.compile(str(p), doraise=True)
    print(f"[edit] {name}: added a 5th pdflatex pass in {k} place(s)")
print("done")
