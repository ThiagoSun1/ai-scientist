#!/usr/bin/env python3
"""Does the model stop after a few tokens when the prompt is a lone SYSTEM message?
Run on the Ollama node:  python test_prompt_role.py [model] [trials]
"""
import json, sys, urllib.request

MODEL = sys.argv[1] if len(sys.argv) > 1 else "qwen3-coder-16cpu"
N = int(sys.argv[2]) if len(sys.argv) > 2 else 12
URL = "http://127.0.0.1:11434/v1/chat/completions"

PROMPT = (
    "# Introduction\nYou are an AI researcher who is looking to publish a paper that will contribute "
    "significantly to the field. You have an idea and want to run a baseline experiment.\n\n"
    "# Research idea\nTitle: Hierarchical self-attention for tabular data. Hypothesis: small cascaded "
    "attention layers can capture multi-level feature interactions in tabular data.\n\n"
    "# Instructions\n" + "\n".join(
        f"- Guideline {i}: write clear, self-contained, runnable PyTorch code; print metrics; save results "
        f"to the working directory; do not use external files." for i in range(1, 25)
    ) + "\n\n# Response format\nFirst write a short plan in prose, then ONE python code block "
    "(```python ... ```) containing the complete script."
)


def call(messages):
    body = json.dumps({"model": MODEL, "messages": messages, "temperature": 0.7, "max_tokens": 1500}).encode()
    req = urllib.request.Request(URL, body, {"Content-Type": "application/json"})
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    r = json.load(opener.open(req, timeout=600))
    return r["usage"]["completion_tokens"], (r["choices"][0]["message"].get("content") or "")


def run(label, messages):
    toks = []
    for i in range(N):
        t, txt = call(messages)
        toks.append(t)
        print(f"  {label} #{i+1}: {t:5d} tokens  head={txt[:40]!r}", flush=True)
    junk = sum(t <= 20 for t in toks)
    print(f"==> {label}: {junk}/{N} junk replies (<=20 tokens); tokens={sorted(toks)}\n")
    return junk


print(f"model={MODEL}  trials={N}  (first call loads the model, may be slow)\n")
a = run("A lone SYSTEM", [{"role": "system", "content": PROMPT}])
b = run("B USER       ", [{"role": "user", "content": PROMPT}])
print("RESULT:", "system-only is the problem; user role fixes it" if a > b else
      "no difference seen in this test (send me the output)")
