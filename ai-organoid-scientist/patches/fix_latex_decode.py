#!/usr/bin/env python3
"""Fix UnicodeDecodeError in the writeup's LaTeX subprocess calls (decode with errors=replace)."""
import pathlib, shutil, sys

root = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
bad = False
for name in ("perform_icbinb_writeup.py", "perform_writeup.py"):
    p = root / "ai_scientist" / name
    if not p.exists():
        print(f"[FAIL] {p} missing")
        bad = True
        continue
    t = p.read_text()
    new = t
    n_text = 0
    if 'errors="replace"' not in new:
        n_text = new.count("text=True,")
        new = new.replace("text=True,", 'text=True, encoding="utf-8", errors="replace",')
    new = new.replace("def compile_latex(cwd, pdf_file, timeout=30):",
                      "def compile_latex(cwd, pdf_file, timeout=180):")
    if new == t:
        print(f"[skip] {name}: already fixed")
        continue
    try:
        compile(new, str(p), "exec")
    except SyntaxError as e:
        print(f"[FAIL] {name}: would not compile ({e}); unchanged")
        bad = True
        continue
    bak = p.with_name(p.name + ".before_decodefix")
    if not bak.exists():
        shutil.copy2(p, bak)
    p.write_text(new)
    print(f"[ok]   {name}: {n_text} subprocess call(s) made decode-safe; compile_latex timeout=180")
sys.exit(1 if bad else 0)
