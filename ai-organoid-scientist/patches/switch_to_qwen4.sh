#!/usr/bin/env bash
# Switch the pipeline to Qwen4 (writer / generalist / vision) with qwen3.8 as an independent reviewer,
# running on the NEW Ollama (0.40.21). Safe to re-run. Backups: <file>.before_qwen4
set -u
NEW=/path/to/work/ollama_v0.40.21/bin/ollama
REPO=/path/to/work/AI-Scientist-v2
export no_proxy=localhost,127.0.0.1,::1 NO_PROXY=localhost,127.0.0.1,::1
say(){ echo; echo "== $*"; }

say "1/7 is qwen4 fully downloaded?"
OLLAMA_HOST=127.0.0.1:11435 $NEW list 2>/dev/null | grep -q "^qwen4:35b-a3b" || { echo "STOPPED: qwen4:35b-a3b is not in the model list yet. Wait for the pull to print success, then re-run."; exit 1; }
echo "qwen4:35b-a3b present"

say "2/7 nothing from the pipeline may be running"
if pgrep -f "launch_scientist_bfts|finish_run.py|perform_ideation" >/dev/null; then echo "STOPPED: a pipeline process is running; stop it first."; exit 1; fi
echo "ok"

say "3/7 restart Ollama on the new version (default port 11434)"
pkill -f "ollama serve"; sleep 5; pkill -f llama-server; sleep 2
mkdir -p /path/to/work/ollama_logs
OLLAMA_HOST=127.0.0.1:11434 OLLAMA_MODELS=/path/to/work/ollama_models OLLAMA_NUM_PARALLEL=2 OLLAMA_MAX_LOADED_MODELS=3 OLLAMA_KEEP_ALIVE=24h \
  nohup $NEW serve > /path/to/work/ollama_logs/ollama_server_$(date +%Y%m%d_%H%M).log 2>&1 &
for i in $(seq 1 30); do curl --noproxy '*' -s -m 2 http://127.0.0.1:11434/api/tags >/dev/null && break; sleep 2; done
export OLLAMA_HOST=127.0.0.1:11434
$NEW --version

say "4/7 create the model tags"
printf 'FROM qwen4:35b-a3b\nPARAMETER num_ctx 65536\n' > /tmp/mf.general && $NEW create ais-general -f /tmp/mf.general || { echo "STOPPED: could not create ais-general"; exit 1; }
printf 'FROM qwen3.8:27b\nPARAMETER num_ctx 65536\n' > /tmp/mf.review && $NEW create ais-review -f /tmp/mf.review || { echo "STOPPED: could not create ais-review"; exit 1; }
$NEW cp ais-general ollama/ais-general; $NEW cp ais-review ollama/ais-review
$NEW list | grep -E "NAME|ais-|qwen4|qwen3"

say "5/7 point the scripts at the new setup"
python3 - <<'PY'
import pathlib, re, shutil
repo = pathlib.Path("/path/to/work/AI-Scientist-v2")
def edit(name, fn, label):
    p = repo / name
    if not p.exists():
        print(f"[skip] {name}: not found"); return
    t = p.read_text(); n = fn(t)
    if n == t:
        print(f"[ok-already] {name}: {label}"); return
    b = p.with_name(p.name + ".before_qwen4")
    if not b.exists(): shutil.copy2(p, b)
    p.write_text(n); print(f"[edit] {name}: {label}")
newbin = lambda t: t.replace("/path/to/work/ollama_install/bin", "/path/to/work/ollama_v0.40.21/bin")
edit("node_env.sh", newbin, "uses the new Ollama binary")
edit("run_organoid.sh", lambda t: newbin(t).replace("--model_review $MODEL", "--model_review ollama/ais-review"), "new Ollama; reviewer = ais-review")
edit("resume_organoid.sh", lambda t: t.replace("--model_review ollama/ais-general", "--model_review ollama/ais-review"), "reviewer = ais-review")
def llm(t):
    if '"ollama/ais-review"' in t: return t
    m = re.search(r"AVAILABLE_LLMS = \[", t)
    return t[:m.end()] + '\n    "ollama/ais-review",' + t[m.end():] if m else t
edit("ai_scientist/llm.py", llm, "ais-review allowed as an LLM")
PY

say "6/7 smoke test: one short question to each model (the first call loads the model, allow a few minutes)"
python3 - <<'PY'
import json, time, urllib.request
op = urllib.request.build_opener(urllib.request.ProxyHandler({}))
for m in ("ais-general", "ollama/ais-general", "ais-review", "ais-coder"):
    body = {"model": m, "max_tokens": 1500, "messages": [{"role": "user", "content": "Reply with exactly: OK"}]}
    req = urllib.request.Request("http://127.0.0.1:11434/v1/chat/completions", data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    t0 = time.time()
    try:
        r = json.loads(op.open(req, timeout=900).read())
        ch = r["choices"][0]; msg = ch["message"]
        print(f"{m:20s} finish={ch['finish_reason']:7s} reply={(msg.get('content') or '')[:40]!r} thinking_chars={len(msg.get('reasoning') or '')} tokens={r['usage']['completion_tokens']} {time.time()-t0:.0f}s")
    except Exception as e:
        print(f"{m:20s} FAILED: {str(e)[:120]}")
PY

say "7/7 done"
echo "Next: in a shell with the TeX modules loaded run:  cd $REPO && python preflight.py"
