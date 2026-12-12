#!/usr/bin/env python3
"""Make the 10-page writer accept any reasonable LaTeX reply (```latex, ```tex, a bare ``` block, or raw \\documentclass...\\end{document})
and print what the model sent when nothing usable is found, instead of failing silently. Idempotent. Backup: perform_writeup.py.before_latexextract
    python patch_latex_extract.py /path/to/work/AI-Scientist-v2
"""
import pathlib, re, shutil, sys
root = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
p = root / "ai_scientist" / "perform_writeup.py"
t = p.read_text()
if "_LATEX_EXTRACT_PATCH" in t:
    print("[ok-already] perform_writeup.py: already patched"); sys.exit(0)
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
pat = re.compile(r're\.search\(r"```latex\(\.\*\?\)```",\s*([A-Za-z_][A-Za-z_0-9\.]*),\s*re\.DOTALL\)')
n, k = pat.subn(r"_latex_match(\1)", t)
if k == 0:
    sys.exit("[FAIL] no 're.search(r\"```latex(.*?)```\", ..., re.DOTALL)' calls found; nothing changed")
n = n.replace(anchor, HELPER + anchor, 1)
compile(n, str(p), "exec")
shutil.copy2(p, p.with_name(p.name + ".before_latexextract"))
p.write_text(n)
print(f"[edit] perform_writeup.py: {k} LaTeX extraction call(s) now accept ```latex, ```tex, bare blocks and raw documents; failures print the reply")
