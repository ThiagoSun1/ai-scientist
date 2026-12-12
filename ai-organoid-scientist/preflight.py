#!/usr/bin/env python3
"""Pre-flight check for the writeup + review stage. Run in the shell where the TeX modules are loaded."""
import base64, glob, json, os, re, shutil, subprocess, sys, time, urllib.request
REPO = "/path/to/work/AI-Scientist-v2"
RUN = glob.glob(f"{REPO}/experiments/*regulatory_wiring*")[0]
bad = []
def ok(name, cond, detail=""):
    print(("[ok]   " if cond else "[FAIL] ") + name + (f"   {detail}" if detail else ""), flush=True)
    if not cond: bad.append(name)
def run(cmd, **kw):
    return subprocess.run(cmd, shell=True, capture_output=True, text=True, **kw)
def api(path, body=None, timeout=900):
    op = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    req = urllib.request.Request("http://127.0.0.1:11434" + path, data=json.dumps(body).encode() if body else None,
                                 headers={"Content-Type": "application/json"})
    return json.loads(op.open(req, timeout=timeout).read())

print("== TeX and PDF tools")
for t in ("pdflatex", "bibtex", "chktex", "pdftotext"):
    p = shutil.which(t)
    ok(f"{t} found and not the conda copy", bool(p) and "mamba1" not in p, p or "not found")
ok("pdflatex is TeX Live 2024", "texlive/2024" in (shutil.which("pdflatex") or ""))
cands = glob.glob(f"{REPO}/ai_scientist/blank*latex*")
if cands:
    tmp = "/tmp/texcheck"; shutil.rmtree(tmp, ignore_errors=True); shutil.copytree(cands[0], tmp)
    run("pdflatex -interaction=nonstopmode template.tex; bibtex template; pdflatex -interaction=nonstopmode template.tex; pdflatex -interaction=nonstopmode template.tex", cwd=tmp, timeout=400)
    ok("the real paper template compiles to a PDF", os.path.exists(f"{tmp}/template.pdf"), cands[0].split("/")[-1])
else:
    ok("paper template folder found", False, "no blank*latex* folder in ai_scientist/")

print("== config")
ok("VLM_MODEL is ollama/ais-general", os.environ.get("VLM_MODEL") == "ollama/ais-general", os.environ.get("VLM_MODEL", "unset"))
ok("ais-general allowed as vision model", "ais-general" in open(f"{REPO}/ai_scientist/vlm.py").read())
ok("ais-general and ais-coder allowed as LLMs", all(x in open(f"{REPO}/ai_scientist/llm.py").read() for x in ("ais-general", "ais-coder")))
figs = sorted(glob.glob(f"{RUN}/figures/*.png"))
ok("figures present", len(figs) >= 8, f"{len(figs)} png files")
os.environ["AI_SCIENTIST_ROOT"] = REPO; sys.path.insert(0, REPO); os.chdir(REPO)
try:
    import launch_scientist_bfts, ai_scientist.perform_icbinb_writeup, ai_scientist.perform_llm_review, ai_scientist.perform_vlm_review
    ok("pipeline modules import", True)
except Exception as e:
    ok("pipeline modules import", False, repr(e)[:200])

print("== disk")
for line in run("checkquota 2>/dev/null | grep -E '^/home|^/data:'").stdout.splitlines():
    tk = line.split()
    try:
        ok(f"quota {tk[0]} not nearly full", float(tk[5].rstrip('%')) < 97, f"{tk[1]} {tk[2]} of {tk[3]} {tk[4]} ({tk[5]})")
    except Exception:
        print("      could not read:", line)

print("== network")
try:
    with urllib.request.urlopen("https://eutils.ncbi.nlm.nih.gov/entrez/eutils/einfo.fcgi?db=pubmed&retmode=json", timeout=30) as r:
        ok("PubMed reachable", r.status == 200)
except Exception as e:
    ok("PubMed reachable", False, repr(e)[:150])

print("== models (this loads the model; allow 1-3 minutes)")
try:
    tags = [m["name"] for m in api("/api/tags")["models"]]
    ok("Ollama up with both tags", all(any(t.startswith(x) for t in tags) for x in ("ais-general", "ais-coder")))
    m = re.search(r"num_ctx\s+(\d+)", api("/api/show", {"model": "ais-general"}).get("parameters", ""))
    ok("ais-general num_ctx >= 65536", bool(m) and int(m.group(1)) >= 65536, m.group(1) if m else "not set")
    text = " ".join(f"Sentence {i} about single cell gene expression in liver organoids and primary tissue donors {i * 7919 % 10007}." for i in range(2000))
    t0 = time.time()
    r = api("/api/chat", {"model": "ais-general", "stream": False, "options": {"num_predict": 16},
            "messages": [{"role": "user", "content": text + "\n\nReply with the single word OK."}]})
    n = r.get("prompt_eval_count") or 0
    ok("long prompt accepted without being cut at 32768", n > 36000, f"{n} prompt tokens in {round(time.time() - t0)}s")
    if figs:
        img = base64.b64encode(open(figs[0], "rb").read()).decode()
        r = api("/api/chat", {"model": "ais-general", "stream": False, "options": {"num_predict": 200},
                "messages": [{"role": "user", "content": "Describe this figure in one sentence.", "images": [img]}]})
        msg = r["message"]
        ok("vision model can read a figure", bool((msg.get("content") or msg.get("thinking") or "").strip()), figs[0].split("/")[-1])
except Exception as e:
    ok("model checks", False, repr(e)[:200])

print()
print("ALL CLEAR - safe to run finish_run.py" if not bad else "PROBLEMS: " + "; ".join(bad))
sys.exit(1 if bad else 0)
