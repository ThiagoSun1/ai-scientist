#!/usr/bin/env python3
"""Make the writeup use a vision model (env VLM_MODEL) for figure-description calls."""
import pathlib, shutil, sys

root = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve() / "ai_scientist"
bad = False


def edit(path, old, new, marker, label):
    global bad
    t = path.read_text()
    if marker in t:
        print(f"[skip] {label}: already applied")
        return
    if t.count(old) != 1:
        print(f"[FAIL] {label}: anchor found {t.count(old)}x (expected 1); unchanged")
        bad = True
        return
    t = t.replace(old, new)
    try:
        compile(t, str(path), "exec")
    except SyntaxError as e:
        print(f"[FAIL] {label}: would not compile ({e}); unchanged")
        bad = True
        return
    shutil.copy2(path, path.with_name(path.name + ".before_vlmfix"))
    path.write_text(t)
    print(f"[ok]   {label}")


edit(root / "vlm.py",
     '    "ollama/z-uo/qwen2.5vl_tools:32b",\n',
     '    "ollama/z-uo/qwen2.5vl_tools:32b",\n    "ollama/qwen3-vl-16cpu",  # _VLM_MODEL_PATCH\n',
     "_VLM_MODEL_PATCH", "vlm.py: add qwen3-vl-16cpu to AVAILABLE_VLMS")

for name in ("perform_icbinb_writeup.py", "perform_writeup.py"):
    edit(root / name,
         "create_vlm_client(small_model)",
         'create_vlm_client(os.environ.get("VLM_MODEL", small_model))',
         'os.environ.get("VLM_MODEL"', f"{name}: use VLM_MODEL for vision calls")

sys.exit(1 if bad else 0)
