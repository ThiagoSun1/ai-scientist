#!/usr/bin/env python3
"""Fix empty model replies in llm.py (ollama branch): bigger token cap + retry + diagnostics."""
import pathlib, shutil, sys

root = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
p = root / "ai_scientist" / "llm.py"
t = p.read_text()
if "_EMPTY_REPLY_PATCH" in t:
    sys.exit("[skip] already applied")

old = '''    elif model.startswith("ollama/"):
        new_msg_history = msg_history + [{"role": "user", "content": msg}]
        response = client.chat.completions.create(
            model=model.replace("ollama/", ""),
            messages=[
                {"role": "system", "content": system_message},
                *new_msg_history,
            ],
            temperature=temperature,
            max_tokens=MAX_NUM_TOKENS,
            n=1,
            stop=None,
        )
        content = response.choices[0].message.content
        new_msg_history = new_msg_history + [{"role": "assistant", "content": content}]
'''
new = '''    elif model.startswith("ollama/"):
        new_msg_history = msg_history + [{"role": "user", "content": msg}]
        # _EMPTY_REPLY_PATCH: retry empty replies and log the reason
        content = ""
        for _try in range(4):
            response = client.chat.completions.create(
                model=model.replace("ollama/", ""),
                messages=[
                    {"role": "system", "content": system_message},
                    *new_msg_history,
                ],
                temperature=temperature,
                max_tokens=MAX_NUM_TOKENS,
                n=1,
                stop=None,
            )
            _ch = response.choices[0]
            content = _ch.message.content
            if content and content.strip():
                break
            _u = getattr(response, "usage", None)
            print(
                f"[empty reply] attempt {_try + 1}/4 finish_reason={_ch.finish_reason} "
                f"completion_tokens={getattr(_u, 'completion_tokens', '?')} "
                f"reasoning_chars={len(getattr(_ch.message, 'reasoning', None) or '')}",
                flush=True,
            )
        content = content or ""
        new_msg_history = new_msg_history + [{"role": "assistant", "content": content}]
'''
if t.count(old) != 1:
    sys.exit(f"[FAIL] ollama branch found {t.count(old)}x (expected 1); nothing changed")
t = t.replace(old, new)
if "MAX_NUM_TOKENS = 4096" in t:
    t = t.replace("MAX_NUM_TOKENS = 4096", "MAX_NUM_TOKENS = 16384", 1)
try:
    compile(t, str(p), "exec")
except SyntaxError as e:
    sys.exit(f"[FAIL] would not compile ({e}); nothing changed")
shutil.copy2(p, p.with_name(p.name + ".before_emptyfix"))
p.write_text(t)
print("[ok] llm.py patched: MAX_NUM_TOKENS=16384, empty-reply retry + diagnostics")
