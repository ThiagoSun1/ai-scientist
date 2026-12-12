#!/usr/bin/env python3
"""Let gemini-4-hydrogen review figures (ai_scientist/vlm.py). Ollama models keep working exactly as before. Idempotent. Backup: vlm.py.before_gemini"""
import pathlib, py_compile, shutil, sys
root = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
p = root / "ai_scientist" / "vlm.py"; t = p.read_text()
if "_GEMINI_VLM_PATCH" in t: print("[ok-already] vlm.py: Gemini allowed"); sys.exit(0)
n_calls = t.count('model.startswith("ollama/")')
anchor_list = "AVAILABLE_VLMS = ["
anchor_cc = '    elif model.startswith(("ollama/", "gemini")):\n        print(f"Using Ollama API with model {model}.")'
t2 = t.replace(anchor_list, anchor_list + '\n    "gemini-4-hydrogen",  # _GEMINI_VLM_PATCH', 1)
t2 = t2.replace('model.startswith("ollama/")', 'model.startswith(("ollama/", "gemini"))')
if anchor_list not in t or t2.count(anchor_cc) != 1:
    sys.exit(f"[FAIL] anchors not found (list={anchor_list in t}, create_client={t2.count(anchor_cc)}); nothing changed")
t2 = t2.replace(anchor_cc,
    '    elif model.startswith("gemini"):\n        print(f"Using Gemini API with model {model}.")\n'
    '        return openai.OpenAI(\n            api_key=os.environ["GEMINI_API_KEY"],\n'
    '            base_url="https://generativelanguage.googleapis.com/v1beta/openai/",\n        ), model\n'
    '    elif model.startswith("ollama/"):\n        print(f"Using Ollama API with model {model}.")')
b = p.with_name(p.name + ".before_gemini")
if not b.exists(): shutil.copy2(p, b)
p.write_text(t2); py_compile.compile(str(p), doraise=True)
print(f"[edit] vlm.py: gemini-4-hydrogen added to AVAILABLE_VLMS; {n_calls - 1} call branches accept gemini; create_client has a Gemini branch")
