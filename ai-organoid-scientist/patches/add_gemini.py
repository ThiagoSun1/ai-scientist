#!/usr/bin/env python3
"""Teach the pipeline the model name 'gemini-4-hydrogen' (Gemini API, free tier). Ollama models are not touched. Idempotent. Backups: <file>.before_gemini
    python add_gemini.py /path/to/work/AI-Scientist-v2
"""
import pathlib, py_compile, re, shutil, sys
root = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
def put(p, new):
    b = p.with_name(p.name + ".before_gemini")
    if not b.exists(): shutil.copy2(p, b)
    p.write_text(new); py_compile.compile(str(p), doraise=True)

p = root / "ai_scientist" / "llm.py"; t = p.read_text()
if '"gemini-4-hydrogen"' in t: print("[ok-already] llm.py: gemini-4-hydrogen allowed")
else:
    m = re.search(r"AVAILABLE_LLMS = \[", t)
    if not m: sys.exit("[FAIL] AVAILABLE_LLMS not found in llm.py; nothing changed")
    put(p, t[: m.end()] + '\n    "gemini-4-hydrogen",' + t[m.end():]); print("[edit] llm.py: gemini-4-hydrogen added to AVAILABLE_LLMS")

p = root / "ai_scientist" / "treesearch" / "backend" / "backend_openai.py"; t = p.read_text()
if "_GEMINI_PATCH" in t: print("[ok-already] backend_openai.py: Gemini branch present")
else:
    old = '    if model.startswith("ollama/"):\n        client = openai.OpenAI('
    new = ('    if model.startswith("gemini"):  # _GEMINI_PATCH\n        import os as _os\n        client = openai.OpenAI(\n            api_key=_os.environ["GEMINI_API_KEY"],\n'
           '            base_url="https://generativelanguage.googleapis.com/v1beta/openai/",\n            max_retries=max_retries,\n        )\n'
           '    elif model.startswith("ollama/"):\n        client = openai.OpenAI(')
    old2 = 'startswith("ollama/") and system_message and not user_message:'
    new2 = 'startswith(("ollama/", "gemini")) and system_message and not user_message:'
    if t.count(old) != 1 or t.count(old2) != 1: sys.exit(f"[FAIL] backend_openai.py anchors found {t.count(old)}x / {t.count(old2)}x (expected 1 / 1); nothing changed")
    put(p, t.replace(old, new).replace(old2, new2)); print("[edit] backend_openai.py: gemini models use Google's endpoint; lone system prompt sent as a user message")
print("done")
