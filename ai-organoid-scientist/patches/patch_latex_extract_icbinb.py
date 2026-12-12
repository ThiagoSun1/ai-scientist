#!/usr/bin/env python3
"""Tolerant LaTeX extraction for the 4-page (icbinb) writer, which is the one that works. Idempotent.
    python patch_latex_extract_icbinb.py /path/to/work/AI-Scientist-v2      Backup: perform_icbinb_writeup.py.before_latexextract
"""
import pathlib, re, shutil, sys
root = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
p = root / "ai_scientist" / "perform_icbinb_writeup.py"
t = p.read_text()
if "_LATEX_EXTRACT_PATCH" in t:
    print("[ok-already] perform_icbinb_writeup.py: already patched"); sys.exit(0)
HELPER = '''# _LATEX_EXTRACT_PATCH
class _LatexMatch:
    def __init__(self, s):
        self.s = s

    def group(self, i=1):
        return self.s


def _latex_match(text):
    """Return an object whose group(1) is the LaTeX document found in a model reply, or None."""
    import re as _re

    text = text or ""
    blocks = _re.findall(r"```[ \\t]*(?:latex|tex)?[ \\t]*\\r?\\n(.*?)```", text, _re.DOTALL | _re.IGNORECASE)
    good = [b for b in blocks if "\\\\begin{document}" in b or "\\\\documentclass" in b] or blocks
    if good:
        return _LatexMatch(max(good, key=len).strip())
    m = _re.search(r"(\\\\documentclass.*?\\\\end\\{document\\})", text, _re.DOTALL)
    if m:
        return _LatexMatch(m.group(1).strip())
    print(f"[writeup] NO LaTeX found in the model reply ({len(text)} characters). Start: {text[:300]!r} ... End: {text[-200:]!r}")
    return None


'''
anchor = "def perform_writeup("
if t.count(anchor) != 1:
    sys.exit(f"[FAIL] anchor 'def perform_writeup(' found {t.count(anchor)}x; nothing changed")
pat = re.compile(r're\.search\(\s*r"```latex\(\.\*\?\)```",\s*([A-Za-z_][A-Za-z_0-9\.]*),\s*re\.DOTALL\s*\)')
n, k = pat.subn(r"_latex_match(\1)", t)
left = len(re.findall(r'```latex\(\.\*\?\)```', n))
if k == 0:
    sys.exit(f"[FAIL] no extraction calls matched ({left} raw patterns present, different form); nothing changed - send me: grep -n 'latex(' ai_scientist/perform_icbinb_writeup.py")
n = n.replace(anchor, HELPER + anchor, 1)
compile(n, str(p), "exec")
shutil.copy2(p, p.with_name(p.name + ".before_latexextract"))
p.write_text(n)
print(f"[edit] perform_icbinb_writeup.py: {k} extraction call(s) now tolerant; raw old-style patterns left: {left}")
