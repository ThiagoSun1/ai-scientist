#!/usr/bin/env python3
"""Put the author name on every paper and remove 'Under review ... ICLR 2025' / 'double-blind review'. Idempotent.
    python patch_author.py /path/to/work/AI-Scientist-v2 [--name "Thiago Sun"] [--run experiments/<run folder>]
1. blank_icbinb_latex/iclr2025.sty: always 'final' mode (shows the author, no line-number ruler), empty header, no 'Anonymous authors' text.
2. blank_icbinb_latex/template.tex: \\author{<name>}.
3. perform_icbinb_writeup.py / perform_writeup.py: before every compile the author line is forced to <name> (the writer model rewrites template.tex).
4. --run: the same fixes for an existing run's latex/ folder.   Backups: <file>.before_author
"""
import argparse, os, pathlib, py_compile, re, shutil, sys
ap = argparse.ArgumentParser(); ap.add_argument("root"); ap.add_argument("--name", default="Thiago Sun"); ap.add_argument("--run", default=None)
a = ap.parse_args(); root = pathlib.Path(a.root).resolve(); NAME = a.name

def put(p, new):
    b = p.with_name(p.name + ".before_author")
    if not b.exists(): shutil.copy2(p, b)
    p.write_text(new)

def set_author(tex):
    """replace the whole \\author{...} (balanced braces) with \\author{NAME}; add one if missing"""
    i = tex.find("\\author{")
    if i < 0:
        j = tex.find("\\begin{document}")
        return tex if j < 0 else tex[:j] + "\\author{" + NAME + "}\n\n" + tex[j:]
    k, depth = i + len("\\author"), 0
    while k < len(tex):
        if tex[k] == "{": depth += 1
        elif tex[k] == "}":
            depth -= 1
            if depth == 0: break
        k += 1
    return tex[:i] + "\\author{" + NAME + "}" + tex[k + 1:]

def fix_sty(t):
    t = t.replace("\\iclrfinalfalse", "\\iclrfinaltrue", 1)
    t = re.sub(r"\\lhead\{[^}]*\}", r"\\lhead{}", t)
    t = t.replace("Anonymous authors\\\\Paper under double-blind review", NAME)
    return t

def fix_folder(folder, label):
    sty, tex = folder / "iclr2025.sty", folder / "template.tex"
    for p, fn in ((sty, fix_sty), (tex, set_author)):
        if not p.exists(): print(f"[skip] {label}/{p.name}: not found"); continue
        t = p.read_text(); n = fn(t)
        if n == t: print(f"[ok-already] {label}/{p.name}")
        else: put(p, n); print(f"[edit] {label}/{p.name}")
    if sty.exists():
        left = [l.strip() for l in sty.read_text().splitlines() if re.search(r"(?i)under review|double-blind|ICLR 2025", l) and not l.strip().startswith("%")]
        if left: print(f"       note: these lines in {sty.name} still mention it (comments aside):", *left[:4], sep="\n         ")

fix_folder(root / "ai_scientist" / "blank_icbinb_latex", "blank_icbinb_latex")
if a.run: fix_folder(pathlib.Path(a.run).resolve() / "latex", "run latex")

HOOK = '''

# _AUTHOR_PATCH: force the author line before every compile (the writer model rewrites template.tex)
def _force_author(cwd):
    import os as _os
    p = _os.path.join(cwd, "template.tex")
    try:
        t = open(p, encoding="utf-8", errors="replace").read()
    except OSError:
        return
    i = t.find("\\\\author{")
    if i < 0:
        j = t.find("\\\\begin{document}")
        n = t if j < 0 else t[:j] + "\\\\author{__NAME__}\\n\\n" + t[j:]
    else:
        k, d = i + len("\\\\author"), 0
        while k < len(t):
            if t[k] == "{": d += 1
            elif t[k] == "}":
                d -= 1
                if d == 0: break
            k += 1
        n = t[:i] + "\\\\author{__NAME__}" + t[k + 1:]
    if n != t:
        open(p, "w", encoding="utf-8").write(n)


_compile_latex_orig = compile_latex


def compile_latex(cwd, pdf_file, *args, **kwargs):
    _force_author(cwd)
    return _compile_latex_orig(cwd, pdf_file, *args, **kwargs)
'''.replace("__NAME__", NAME)
for fn in ("perform_icbinb_writeup.py", "perform_writeup.py"):
    p = root / "ai_scientist" / fn
    if not p.exists(): print(f"[skip] {fn}: not found"); continue
    t = p.read_text()
    if "_AUTHOR_PATCH" in t:
        print(f"[ok-already] {fn}: author hook"); continue
    if t.count("def compile_latex(") != 1: print(f"[WARN] {fn}: 'def compile_latex(' found {t.count('def compile_latex(')}x; hook not added"); continue
    n = t.rstrip("\n") + "\n" + HOOK
    compile(n, str(p), "exec"); put(p, n); py_compile.compile(str(p), doraise=True); print(f"[edit] {fn}: author forced before every compile")
print("done")
