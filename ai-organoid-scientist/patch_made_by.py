#!/usr/bin/env python3
"""Every NEW run labels each tree node with the model that made it. Idempotent. Backups: <file>.before_madeby
    python patch_made_by.py /path/to/work/AI-Scientist-v2        (model_names.py must be in the same folder as this script)
1. copies model_names.py to ai_scientist/model_names.py
2. treesearch/utils/tree_export.py: each node gets a 'made_by' entry (code model = who made the node; feedback / plot models
   as 'checked by'), with real model names asked from Ollama. Stamped ONCE per node in <stage folder>/node_models.json,
   so a later model change (e.g. on resume) does not relabel old nodes.
3. treesearch/utils/viz_templates/template.js: clicking a node shows a 'Made by' box at the top of the details panel.
4. review_fix_loop.py: records writer / reviewer / coder (real names) for every attempt in review_rounds/summary.json.
5. launch_scientist_bfts.py and finish_run.py: record the write-up / citation / review / plot models in <run>/models_used.json.
"""
import pathlib, py_compile, re, shutil, sys

root = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
here = pathlib.Path(__file__).resolve().parent
ok = True


def put(p, new, compile_py=True):
    b = p.with_name(p.name + ".before_madeby")
    if not b.exists():
        shutil.copy2(p, b)
    p.write_text(new)
    if compile_py and p.suffix == ".py":
        py_compile.compile(str(p), doraise=True)


def fail(msg):
    global ok
    ok = False
    print("[FAIL]", msg)


# 1 ------------------------------------------------------------------ model_names.py
src, dst = here / "model_names.py", root / "ai_scientist" / "model_names.py"
if not src.exists() and not dst.exists():
    sys.exit("[FAIL] model_names.py not found next to this script; nothing changed")
if src.exists() and (not dst.exists() or dst.read_text() != src.read_text()):
    shutil.copy2(src, dst); py_compile.compile(str(dst), doraise=True); print("[edit] ai_scientist/model_names.py installed")
else:
    print("[ok-already] ai_scientist/model_names.py")
sys.path.insert(0, str(root))
from ai_scientist.model_names import MADE_BY_JS, CALL_ANCHOR, CALL_NEW  # noqa: E402

# 2 ------------------------------------------------------------------ tree_export.py
HELPER = '''

# _MADE_BY_PATCH: which model made each node (stamped once per node in node_models.json)
def _made_by(cfg, jou, out_path):
    import datetime
    try:
        from ai_scientist.model_names import resolve
    except Exception:
        resolve = lambda x: x

    def g(path):
        try:
            o = cfg
            for k in path.split("."):
                o = getattr(o, k)
            return None if o is None else str(o)
        except Exception:
            return None

    code, fb, vlm = g("agent.code.model"), g("agent.feedback.model"), g("agent.vlm_feedback.model")
    sp = (out_path.parent / "node_models.json") if out_path else None
    side = {}
    if sp is not None and sp.exists():
        try:
            side = json.load(open(sp))
        except Exception:
            side = {}
    out, changed = [], False
    for i, n in enumerate(jou):
        key = str(getattr(n, "id", i))
        if key not in side:
            if getattr(n, "is_seed_agg_node", False):
                what = "wrote the code that combines the seed runs"
            elif getattr(n, "is_seed_node", False):
                what = "same code as its parent, re-run with a different random seed"
            else:
                what = "wrote this node's plan and code"
            rf, rv = resolve(fb), resolve(vlm)
            also = [f"results checked by {rf}" + (" and plots analysed by the same model" if rv == rf else "")]
            if rv and rv != rf:
                also.append(f"plots analysed by {rv}")
            side[key] = {"model": resolve(code), "tag": code, "what": what, "also": also,
                         "when": datetime.datetime.now().strftime("%Y-%m-%d %H:%M")}
            changed = True
        out.append(side[key])
    if sp is not None and changed:
        try:
            with open(sp, "w") as f:
                json.dump(side, f, indent=1)
        except Exception:
            pass
    return out

'''
p = root / "ai_scientist" / "treesearch" / "utils" / "tree_export.py"
t = p.read_text()
if "_MADE_BY_PATCH" in t:
    print("[ok-already] tree_export.py")
else:
    a_def = "\ndef cfg_to_tree_struct("
    a_ret = '        tmp["completed_stages"] = get_completed_stages(log_dir)\n\n    return tmp\n'
    if t.count(a_def) != 1 or t.count(a_ret) != 1:
        fail(f"tree_export.py anchors {t.count(a_def)}/{t.count(a_ret)} (expected 1/1); not changed")
    else:
        t = t.replace(a_def, HELPER + a_def)
        t = t.replace(a_ret, a_ret.replace("\n    return tmp\n", "\n    try:\n        tmp[\"made_by\"] = _made_by(cfg, jou, out_path)\n"
                                                                 "    except Exception as _e:\n        print(f\"made_by labels skipped: {_e}\")\n\n    return tmp\n"))
        put(p, t); print("[edit] tree_export.py: every node gets 'made_by'")

# 3 ------------------------------------------------------------------ template.js
p = root / "ai_scientist" / "treesearch" / "utils" / "viz_templates" / "template.js"
t = p.read_text()
if "_MADE_BY_JS" in t and "showMadeBy(treeData.made_by" in t:
    print("[ok-already] template.js")
elif t.count(CALL_ANCHOR) != 1:
    fail(f"template.js click-handler anchor found {t.count(CALL_ANCHOR)}x (expected 1); not changed")
else:
    t = t.replace(CALL_ANCHOR, CALL_NEW)
    if "_MADE_BY_JS" not in t:
        t = t.rstrip("\n") + "\n" + MADE_BY_JS
    put(p, t); print("[edit] template.js: clicking a node shows 'Made by'")

# 4 ------------------------------------------------------------------ review_fix_loop.py
p = root / "review_fix_loop.py"
if not p.exists():
    print("[skip] review_fix_loop.py not found")
else:
    t = p.read_text()
    if "_MODELS_PATCH" in t:
        print("[ok-already] review_fix_loop.py")
    else:
        a_imp = "from ai_scientist.perform_vlm_review import perform_imgs_cap_ref_review\n"
        a_sum = 'json.dumps({"history": history,'
        n_hist = t.count('history.append({"attempt": ')
        if t.count(a_imp) != 1 or t.count(a_sum) != 1 or n_hist < 1:
            fail(f"review_fix_loop.py anchors {t.count(a_imp)}/{t.count(a_sum)}/{n_hist}; not changed")
        else:
            t = t.replace(a_imp, a_imp + "try:\n    from ai_scientist.model_names import resolve as _mres\nexcept Exception:\n    _mres = lambda m: m\n"
                          "MODELS = {\"writer\": _mres(a.writer), \"reviewer\": _mres(a.reviewer), \"coder\": _mres(a.coder),\n"
                          "          \"tags\": {\"writer\": a.writer, \"reviewer\": a.reviewer, \"coder\": a.coder}}  # _MODELS_PATCH\n"
                          "print(\"models:\", MODELS)\n")
            t = t.replace('history.append({"attempt": ', 'history.append({"models": MODELS, "when": __import__("time").strftime("%Y-%m-%d %H:%M"), "attempt": ')
            t = t.replace(a_sum, 'json.dumps({"models": MODELS, "history": history,')
            put(p, t); print(f"[edit] review_fix_loop.py: models recorded ({n_hist} history entries)")

# 5 ------------------------------------------------------------------ launch_scientist_bfts.py / finish_run.py
REC = ('{ind}try:  # _MODELS_USED_PATCH\n{ind}    from ai_scientist.model_names import record_models as _rec\n'
       '{ind}    _rec(idea_dir, {{"writeup": args.model_writeup, "writeup_small": args.model_writeup_small, "citations": args.model_citation,\n'
       '{ind}                  "review": args.model_review, "plots": args.model_agg_plots}})\n'
       '{ind}except Exception as _e:\n{ind}    print("models_used.json not written:", _e)\n')
for fn, anchor_re in (("launch_scientist_bfts.py", r"(?m)^([ \t]*)os\.makedirs\(idea_dir, exist_ok=True\)\n"),
                      ("finish_run.py", r"(?m)^([ \t]*)log_dirs = sorted\(glob\.glob\(")):
    p = root / fn
    if not p.exists():
        print(f"[skip] {fn} not found"); continue
    t = p.read_text()
    if "_MODELS_USED_PATCH" in t:
        print(f"[ok-already] {fn}"); continue
    ms = list(re.finditer(anchor_re, t))
    if len(ms) != 1:
        fail(f"{fn}: anchor found {len(ms)}x (expected 1); not changed"); continue
    m = ms[0]; rec = REC.format(ind=m.group(1))
    t = t[:m.end()] + rec + t[m.end():] if fn.startswith("launch") else t[:m.start()] + rec + t[m.start():]
    put(p, t); print(f"[edit] {fn}: models written to <run>/models_used.json")

print("done" if ok else "done WITH FAILURES (see [FAIL] lines; those files were not changed)")
