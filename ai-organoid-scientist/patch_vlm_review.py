#!/usr/bin/env python3
"""Allow ollama/ais-review as a picture-reading (VLM) model. Idempotent. Backup: vlm.py.before_vlmreview
    python patch_vlm_review.py /path/to/work/AI-Scientist-v2
"""
import pathlib, re, shutil, sys
root = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
p = root / "ai_scientist" / "vlm.py"
t = p.read_text()
if '"ollama/ais-review"' in t:
    print("[ok-already] vlm.py: ais-review already allowed"); sys.exit(0)
m = re.search(r"AVAILABLE_VLMS = \[", t)
if not m:
    sys.exit("[FAIL] AVAILABLE_VLMS list not found in vlm.py; nothing changed")
n = t[: m.end()] + '\n    "ollama/ais-review",' + t[m.end():]
compile(n, str(p), "exec")
shutil.copy2(p, p.with_name(p.name + ".before_vlmreview")); p.write_text(n)
print("[edit] vlm.py: ollama/ais-review added to AVAILABLE_VLMS")
