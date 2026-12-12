#!/usr/bin/env python3
"""Fix stale model calls in the 10-page writer (msg= -> prompt=), then check every call in the writeup files and launchers against
the real function signatures. Idempotent. Backups: <file>.before_writeupapi.   Run with the pipeline's python (agent_venv):
    python patch_writeup_api.py /path/to/work/AI-Scientist-v2
"""
import ast, importlib, inspect, pathlib, re, shutil, sys

root = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
pw = root / "ai_scientist" / "perform_writeup.py"
t = pw.read_text()
pat = re.compile(r"(get_response_from_llm\(\s*)msg=")
n, k = pat.subn(r"\1prompt=", t)
if k:
    compile(n, str(pw), "exec")
    b = pw.with_name(pw.name + ".before_writeupapi")
    if not b.exists(): shutil.copy2(pw, b)
    pw.write_text(n); print(f"[edit] perform_writeup.py: msg= -> prompt= in {k} call(s)")
else:
    print("[ok-already] perform_writeup.py: no 'msg=' calls left")

sys.path.insert(0, str(root))
import os; os.chdir(root); os.environ.setdefault("AI_SCIENTIST_ROOT", str(root))

def check(path):
    tree = ast.parse(path.read_text()); imported = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module and node.module.startswith("ai_scientist"):
            for a in node.names: imported[a.asname or a.name] = (node.module, a.name)
    out = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in imported:
            mod, nm = imported[node.func.id]
            try: fn = getattr(importlib.import_module(mod), nm)
            except Exception: continue
            try: params = inspect.signature(fn).parameters
            except (TypeError, ValueError): continue
            if any(p.kind == p.VAR_KEYWORD for p in params.values()): continue
            for kw in node.keywords:
                if kw.arg is not None and kw.arg not in params:
                    out.append(f"{path.name} line {node.lineno}: {node.func.id}() has no argument '{kw.arg}' (accepts: {', '.join(params)})")
    return out

print("\n== checking calls against real signatures")
problems = []
for f in ("ai_scientist/perform_writeup.py", "ai_scientist/perform_icbinb_writeup.py", "finish_run.py", "launch_scientist_bfts.py"):
    p = root / f
    if p.exists():
        r = check(p); problems += r
        print(f"[{'ok' if not r else 'PROBLEM'}] {f}")
        for x in r: print("      ", x)
print("\nAll calls match." if not problems else f"\n{len(problems)} mismatch(es) found - send me these lines.")
