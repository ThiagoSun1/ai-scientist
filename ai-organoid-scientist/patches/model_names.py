"""Which real model is behind a model name, plus the 'Made by' box for the tree pages.

Goes into ai_scientist/model_names.py (patch_made_by.py copies it there).
  resolve("ollama/ais-coder")  -> "qwen3-coder-next"   (asks the running Ollama which base model the tag was built from)
  resolve("gemini-4-hydrogen") -> "Gemini 4 Hydrogen (Google API)"
  resolve_at("ollama/ais-general", unix_time) -> the model the tag pointed to at that time (for OLD runs, from TAG_HISTORY)
  record_models(idea_dir, {"writeup": ..., ...})  -> appends to <idea_dir>/models_used.json
  inject_made_by_js(html) -> adds the 'Made by' box code to a tree page (idempotent)
Never raises: if Ollama cannot be asked, the name is returned unchanged.
"""
import datetime, json, os, re, urllib.request

PRETTY = {
    "qwen3-coder-next": "qwen3-coder-next",
    "qwen3.8:27b": "Qwen3.8 27B",
    "qwen4:35b-a3b": "Qwen4 35B-A3B",
    "gemini-4-hydrogen": "Gemini 4 Hydrogen (Google API)",
}

# What the user's Ollama tags pointed to, from `ollama list` / `ollama ps` outputs (only needed for runs made before
# models were recorded automatically). (start time, model)
TAG_HISTORY = {
    "ais-coder": [("2026-12-02 21:00", "qwen3-coder-next")],
    "ais-general": [("2026-12-02 21:00", "qwen3.8:27b"), ("2026-12-05 15:38", "qwen4:35b-a3b")],
    "ais-review": [("2026-12-05 15:38", "qwen3.8:27b")],
}

# Later tag changes are appended to <repo>/tag_history.json by the tag-swap command: [{"tag": "ais-general", "model": "qwen3.8:27b", "start": "YYYY-MM-DD HH:MM"}]
try:
    _extra = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tag_history.json")))
    for _e in _extra:
        TAG_HISTORY.setdefault(_e["tag"], []).append((_e["start"], _e["model"]))
    for _k in TAG_HISTORY:
        TAG_HISTORY[_k].sort()
except Exception:
    pass

_cache = {}


def pretty(name):
    n = str(name)
    if n.endswith(":latest"):
        n = n[: -len(":latest")]
    return PRETTY.get(n, n)


def _bare(model):
    m = str(model)
    return m[len("ollama/"):] if m.startswith("ollama/") else m


def _api(path, payload=None):
    host = os.environ.get("OLLAMA_HOST", "127.0.0.1:11434")
    if not host.startswith("http"):
        host = "http://" + host
    if host.count(":") == 1:
        host += ":11434"
    req = urllib.request.Request(host.rstrip("/") + path, data=None if payload is None else json.dumps(payload).encode(),
                                 headers={"Content-Type": "application/json"})
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))   # never go through the cluster proxy
    with opener.open(req, timeout=5) as r:
        return json.loads(r.read().decode())


def _weights(name):
    """digest of the weights file a model uses (tags made with `ollama create FROM x` share x's weights)"""
    if ("w", name) in _cache:
        return _cache[("w", name)]
    mf = _api("/api/show", {"model": name, "name": name}).get("modelfile", "")
    d = None
    for line in mf.splitlines():
        if line.startswith("FROM "):
            m = re.search(r"sha256[-:]([0-9a-f]{20,})", line)
            if m:
                d = m.group(1)
                break
    _cache[("w", name)] = d
    return d


def resolve(model):
    """real model behind a name used in the pipeline"""
    if not model:
        return None
    m = str(model)
    if m in _cache:
        return _cache[m]
    out = pretty(m)
    bare = _bare(m)
    if m.startswith("ollama/") or bare.startswith("ais-"):
        out = bare
        try:
            w = _weights(bare)
            if w:
                names = [x.get("name") or x.get("model") for x in _api("/api/tags").get("models", [])]
                for other in names:
                    if not other or other.startswith(("ais-", "ollama/")):
                        continue
                    if _weights(other) == w:
                        out = pretty(other)
                        break
        except Exception:
            pass
    _cache[m] = out
    return out


def resolve_at(model, when):
    """model a tag pointed to at a past time (unix seconds); falls back to resolve()"""
    if not model:
        return None
    bare = _bare(model)
    hist = TAG_HISTORY.get(bare)
    if hist and when:
        t = datetime.datetime.fromtimestamp(when).strftime("%Y-%m-%d %H:%M")
        cur = None
        for start, name in hist:
            if t >= start:
                cur = name
        if cur:
            return pretty(cur)
    if bare in TAG_HISTORY:
        return bare
    return resolve(model)


def record_models(idea_dir, roles):
    """append {role: {tag, model}} with a time stamp to <idea_dir>/models_used.json"""
    p = os.path.join(idea_dir, "models_used.json")
    try:
        data = json.load(open(p)) if os.path.exists(p) else []
    except Exception:
        data = []
    data.append({"when": datetime.datetime.now().strftime("%Y-%m-%d %H:%M"),
                 "roles": {r: {"tag": t, "model": resolve(t)} for r, t in roles.items() if t}})
    with open(p, "w") as f:
        json.dump(data, f, indent=1)
    return data[-1]


MADE_BY_JS = r"""
// _MADE_BY_JS: the "Made by" box shown when a node is clicked
function showMadeBy(m) {
  if (!m && typeof window.MADE_BY_DEFAULT !== "undefined") {
    const st = (typeof currentStage !== "undefined" && window.MADE_BY_DEFAULT[currentStage]) ? currentStage : "*";
    m = window.MADE_BY_DEFAULT[st];
  }
  let el = document.getElementById("made_by");
  if (!el) {
    const plan = document.getElementById("plan");
    if (!plan) return;
    el = document.createElement("div");
    el.id = "made_by";
    plan.parentNode.insertBefore(el, plan);
  }
  if (!m) { el.style.display = "none"; return; }
  if (typeof m === "string") m = { model: m };
  const esc = s => String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
  el.style.cssText = "display:block;margin:10px 8px;padding:8px 12px;border-radius:8px;background:#fff8e1;color:#222;" +
    "border:1px solid #e0c060;font:13px/1.45 -apple-system,Segoe UI,Arial,sans-serif;white-space:normal";
  let h = '<div style="font-size:16px"><b>Made by:</b> ' + esc(m.model) + '</div>';
  if (m.what) h += '<div style="color:#555">' + esc(m.what) + '</div>';
  if (m.also && m.also.length) h += '<div style="color:#776;font-size:12px;margin-top:3px">(' + m.also.map(esc).join("; ") + ')</div>';
  const meta = [];
  if (m.tag && m.tag !== m.model) meta.push("name in the pipeline: " + esc(m.tag));
  if (m.when) meta.push(esc(m.when));
  if (meta.length) h += '<div style="color:#998;font-size:11px;margin-top:2px">' + meta.join(" &middot; ") + '</div>';
  el.innerHTML = h;
}
"""

CALL_ANCHOR = "treeData.exec_time?.[nodeIndex] || ''\n        );"
CALL_NEW = CALL_ANCHOR + "\n        showMadeBy(treeData.made_by?.[nodeIndex]);"


def inject_made_by_js(html, default=None):
    """add showMadeBy + its call to a generated tree page; default = {stage or '*': entry} for pages without per-node data"""
    html = re.sub(r"<script>// _MADE_BY_DEFAULT_START.*?// _MADE_BY_DEFAULT_END\n</script>", "", html, flags=re.S)
    if "_MADE_BY_JS" not in html:
        i = html.rfind("</body>")
        if i < 0:
            raise ValueError("no </body>")
        html = html[:i] + "<script>" + MADE_BY_JS + "</script>\n" + html[i:]
    if "showMadeBy(treeData.made_by" not in html:
        if html.count(CALL_ANCHOR) != 1:
            raise ValueError(f"click handler anchor found {html.count(CALL_ANCHOR)} times (expected 1)")
        html = html.replace(CALL_ANCHOR, CALL_NEW)
    if default:
        i = html.rfind("</body>")
        html = html[:i] + "<script>// _MADE_BY_DEFAULT_START\nwindow.MADE_BY_DEFAULT = " + json.dumps(default).replace("</", "<\\/") + ";\n// _MADE_BY_DEFAULT_END\n</script>" + html[i:]
    return html
