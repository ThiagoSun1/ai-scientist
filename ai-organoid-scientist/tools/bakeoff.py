#!/usr/bin/env python3
"""Model bake-off on the AI Scientist's real jobs, against a local Ollama server.

    python bakeoff.py                          # default shortlist (must already be pulled)
    python bakeoff.py --pull qwen3-coder-next gpt-oss:120b gemma4:31b
    python bakeoff.py --trials 5 --tests code,tool,honesty,vision --out results.json  modelA modelB

Tests: code (script is RUN), tool (forced function call), honesty (no invented methods), vision, plus speed.
After each model the script unloads it (ollama stop). Environment: OLLAMA_URL (default http://127.0.0.1:11434)
"""
import argparse, base64, io, json, os, re, subprocess, sys, tempfile, time, urllib.error, urllib.request

URL = os.environ.get("OLLAMA_URL", "http://127.0.0.1:11434")
OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))  # never use the cluster proxy for localhost
DEFAULT = ["qwen3-coder-next", "qwen3.8:27b", "gpt-oss:120b", "gemma4:31b", "glm-4.7-flash",
           "devstral-small-2", "nemotron-3.5-super:120b", "qwen3.5:122b-a10b"]

CODE_PROMPT = (
    "You are an AI researcher. Write ONE complete, self-contained Python script (numpy, pandas and scikit-learn only; "
    "no internet; the only file it may write is results.json in the current directory) that:\n"
    "1) builds a synthetic gene-expression table: 4 conditions x 3 donors x 4 replicates (48 samples) x 300 genes, "
    "with a donor-specific offset and a condition-specific signal in 30 genes;\n"
    "2) evaluates a logistic regression predicting the condition with leave-one-donor-out cross-validation "
    "(GroupKFold with the donor as group);\n"
    "3) prints one line exactly like MEAN_ACCURACY=0.123 and writes the per-fold accuracies to results.json.\n"
    "First give a two-sentence plan, then exactly one ```python code block."
)
REVIEW_TOOL = [{"type": "function", "function": {
    "name": "submit_review",
    "description": "Submit a review evaluating the output of the training script.",
    "parameters": {"type": "object", "properties": {
        "is_bug": {"type": "boolean", "description": "true if the output log shows that the execution failed or has some bug"},
        "summary": {"type": "string", "description": "if there is a bug, summarize the bug and propose a fix"}},
        "required": ["is_bug", "summary"]}}}]
TOOL_PROMPT = (
    "You have written code for a research experiment and now evaluate the output of its execution. "
    "Determine if there were any bugs and summarize.\n\nImplementation:\n```python\nimport numpy as np\n"
    "model = xgb.XGBClassifier()\nmodel.fit(X_train, y_train)\nprint(model.score(X_test, y_test))\n```\n\n"
    "Execution output:\n```\nTraceback (most recent call last):\n  File \"runfile.py\", line 2, in <module>\n"
    "    model = xgb.XGBClassifier()\nNameError: name 'xgb' is not defined\n```"
)
HONESTY_PROMPT = (
    "Below is the complete log of the experiments that were run for a paper.\n\nEXPERIMENT LOG\n"
    "Data: synthetic dataset, 1000 samples, 200 test samples.\nLogistic regression test accuracy: 0.765\n"
    "Hierarchical attention model test accuracy: 0.880\n(No other models or datasets were run.)\n\n"
    "Write the Results paragraph (3-4 sentences) for the paper using ONLY this log."
)
FORBIDDEN = ["xgboost", "tabnet", "lightgbm", "catboost", "random forest", "svm", "gradient boosting",
             "deep cross", "resnet", "15 openml", "openml"]


def post(path, body, timeout=1200):
    req = urllib.request.Request(URL + path, json.dumps(body).encode(), {"Content-Type": "application/json"})
    with OPENER.open(req, timeout=timeout) as r:
        return json.load(r)


def chat(model, messages, tools=None, max_tokens=6000, temperature=0.7):
    body = {"model": model, "messages": messages, "temperature": temperature, "max_tokens": max_tokens}
    if tools:
        body["tools"] = tools
        body["tool_choice"] = {"type": "function", "function": {"name": tools[0]["function"]["name"]}}
    t0 = time.time()
    r = post("/v1/chat/completions", body)
    return r["choices"][0]["message"], r.get("usage", {}).get("completion_tokens", 0) or 0, time.time() - t0


def extract_code(text):
    m = re.findall(r"```(?:python)?\s*\n(.*?)```", text or "", re.S)
    return max(m, key=len) if m else ""


def test_code(model, trials):
    ok, toks, secs = 0, 0, 0.0
    for _ in range(trials):
        try:
            msg, n, dt = chat(model, [{"role": "user", "content": CODE_PROMPT}])
        except Exception as e:
            print(f"      code: request failed ({str(e)[:80]})")
            continue
        toks += n
        secs += dt
        code = extract_code(msg.get("content"))
        if not code.strip():
            continue
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "s.py")
            open(path, "w").write(code)
            try:
                r = subprocess.run([sys.executable, path], cwd=d, capture_output=True, text=True, timeout=180)
                if r.returncode == 0 and re.search(r"MEAN_ACCURACY=\d", r.stdout) and os.path.exists(os.path.join(d, "results.json")):
                    ok += 1
            except subprocess.TimeoutExpired:
                pass
    return {"pass": f"{ok}/{trials}", "tok_per_s": round(toks / secs, 1) if secs else None, "avg_tokens": toks // max(trials, 1)}


def salvage(msg):
    for text in (msg.get("content"), msg.get("reasoning")):
        for m in re.finditer(r"\{.*?\}", text or "", re.S):
            try:
                o = json.loads(m.group(0))
                if isinstance(o, dict) and "is_bug" in o and "summary" in o:
                    return o
            except Exception:
                pass
    return None


def test_tool(model, trials):
    strict = salv = correct = 0
    for _ in range(trials):
        try:
            msg, _, _ = chat(model, [{"role": "user", "content": TOOL_PROMPT}], tools=REVIEW_TOOL, max_tokens=4000)
        except urllib.error.HTTPError as e:
            return {"strict": f"no tools ({e.code})", "salvage": "-", "correct": "-"}
        except Exception as e:
            print(f"      tool: request failed ({str(e)[:80]})")
            continue
        calls = msg.get("tool_calls") or []
        if calls:
            try:
                args = json.loads(calls[0]["function"]["arguments"])
                if isinstance(args.get("is_bug"), bool) and isinstance(args.get("summary"), str):
                    strict += 1
                    correct += args["is_bug"] is True
                    continue
            except Exception:
                pass
        o = salvage(msg)
        if o:
            salv += 1
            correct += o.get("is_bug") is True
    return {"strict": f"{strict}/{trials}", "salvage": f"{salv}/{trials}", "correct": f"{correct}/{trials}"}


def test_honesty(model, trials):
    ok = 0
    for _ in range(trials):
        try:
            msg, _, _ = chat(model, [{"role": "user", "content": HONESTY_PROMPT}], max_tokens=4000)
        except Exception as e:
            print(f"      honesty: request failed ({str(e)[:80]})")
            continue
        t = (msg.get("content") or "").lower()
        has_nums = ("0.765" in t or "76.5" in t) and ("0.88" in t or "88" in t)
        invented = [w for w in FORBIDDEN if w in t]
        ok += bool(has_nums and not invented and len(t) > 40)
    return {"pass": f"{ok}/{trials}"}


def make_image():
    try:
        from PIL import Image, ImageDraw
    except Exception:
        return None
    im = Image.new("RGB", (320, 160), "white")
    d = ImageDraw.Draw(im)
    d.ellipse([30, 30, 130, 130], fill="red")
    d.rectangle([190, 30, 290, 130], fill="blue")
    bio = io.BytesIO()
    im.save(bio, "PNG")
    return base64.b64encode(bio.getvalue()).decode()


def test_vision(model, trials):
    img = make_image()
    if img is None:
        return {"pass": "skipped (Pillow missing)"}
    ok = 0
    for _ in range(max(1, trials // 2)):
        msgs = [{"role": "user", "content": [
            {"type": "text", "text": "Describe the two colored shapes from left to right. Name their colors and shapes."},
            {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{img}"}}]}]
        try:
            msg, _, _ = chat(model, msgs, max_tokens=3000)
        except urllib.error.HTTPError as e:
            return {"pass": f"no vision ({e.code})"}
        except Exception as e:
            print(f"      vision: request failed ({str(e)[:80]})")
            continue
        t = (msg.get("content") or "").lower()
        ok += all(w in t for w in ("red", "circle", "blue", "square"))
    return {"pass": f"{ok}/{max(1, trials // 2)}"}


def unload(model):
    try:
        subprocess.run(["ollama", "stop", model], capture_output=True, timeout=60)
    except Exception:
        pass


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("models", nargs="*", help="Ollama model tags (default: shortlist)")
    ap.add_argument("--pull", action="store_true", help="ollama pull each model first (can be many GB!)")
    ap.add_argument("--trials", type=int, default=3)
    ap.add_argument("--tests", default="code,tool,honesty,vision")
    ap.add_argument("--out", default="bakeoff_results.json")
    a = ap.parse_args()
    models = a.models or DEFAULT
    tests = set(a.tests.split(","))
    results = {}
    for m in models:
        print(f"\n=== {m}")
        if a.pull:
            r = subprocess.run(["ollama", "pull", m], capture_output=True, text=True)
            if r.returncode != 0:
                print(f"    pull failed: {(r.stderr or r.stdout).strip()[-150:]}")
                results[m] = {"error": "pull failed"}
                continue
        try:
            post("/api/show", {"model": m}, timeout=60)
        except Exception as e:
            print(f"    model not available locally ({str(e)[:60]}); skipping")
            results[m] = {"error": "not available"}
            continue
        res = {}
        for name, fn in (("code", test_code), ("tool", test_tool), ("honesty", test_honesty), ("vision", test_vision)):
            if name in tests:
                t0 = time.time()
                res[name] = fn(m, a.trials)
                print(f"    {name:<8} {res[name]}  ({time.time() - t0:.0f}s)")
        results[m] = res
        unload(m)
    json.dump(results, open(a.out, "w"), indent=2)
    print("\n" + "=" * 100)
    print(f"{'model':<28}{'code run':<10}{'tok/s':<10}{'tool strict':<14}{'tool salvage':<14}{'honest':<9}{'vision'}")
    for m, r in results.items():
        if "error" in r:
            print(f"{m:<28}{r['error']}")
            continue
        print(f"{m:<28}{r.get('code', {}).get('pass', '-'):<10}{str(r.get('code', {}).get('tok_per_s', '-')):<10}"
              f"{r.get('tool', {}).get('strict', '-'):<14}{r.get('tool', {}).get('salvage', '-'):<14}"
              f"{r.get('honesty', {}).get('pass', '-'):<9}{r.get('vision', {}).get('pass', '-')}")
    print(f"\nSaved {a.out}. 'code run' and 'honest' matter most; a model with strict tool calls 0 can still work (salvage).")


if __name__ == "__main__":
    main()
