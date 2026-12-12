#!/usr/bin/env python3
"""Switch which model writes code. The local Qwen coder (ollama/ais-coder) is never removed, so you can always switch back.
    python set_coder.py            # show the current setting
    python set_coder.py gemini     # coder = gemini-4-hydrogen (free Gemini API key in GEMINI_API_KEY)
    python set_coder.py local      # coder = ollama/ais-coder (qwen3-coder-next)
Backups: <file>.before_coder
"""
import pathlib, re, shutil, sys
root = pathlib.Path("/path/to/work/AI-Scientist-v2")
if "--repo" in sys.argv: root = pathlib.Path(sys.argv[sys.argv.index("--repo") + 1])
want = {"gemini": "gemini-4-hydrogen", "local": "ollama/ais-coder"}.get(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1] in ("gemini", "local") else None
RULES = [("bfts_config.yaml", r"(code:\s*\n\s+model:\s*)(\S+)"), ("run_organoid.sh", r"(?m)^(CODER=)(\S+)"),
         ("resume_organoid.sh", r"(--model_agg_plots\s+)(\S+)"), ("review_fix_loop.py", r'(ap\.add_argument\("--coder", default=")([^"]+)(")')]
for name, pat in RULES:
    p = root / name
    if not p.exists(): print(f"[skip] {name}: not found"); continue
    t = p.read_text(); m = re.search(pat, t)
    if not m: print(f"[WARN] {name}: coder setting not found"); continue
    if want is None: print(f"{name:22s} coder = {m.group(2)}"); continue
    if m.group(2) == want: print(f"[ok-already] {name}: {want}"); continue
    b = p.with_name(p.name + ".before_coder")
    if not b.exists(): shutil.copy2(p, b)
    p.write_text(re.sub(pat, lambda mm: mm.group(1) + want + (mm.group(3) if mm.lastindex and mm.lastindex >= 3 else ""), t, count=1)); print(f"[edit] {name}: {m.group(2)} -> {want}")
if want is None: print("\nswitch with:  python set_coder.py gemini   or   python set_coder.py local")
