#!/usr/bin/env python3
"""Review -> fix loop for a FINISHED paper. Run from the AI-Scientist-v2 folder with the TeX modules loaded:
    python review_fix_loop.py experiments/<run folder> [--target 7] [--rounds 20] [--patience N] [--no-figures] [--resume]
Each round: (1) review the current PDF (text review + figure/caption review); (2) send the plot comments to the coder, which rewrites
the plotting script (presentation fixes only, through the fake-data guard); (3) send the text comments to the writer, which rewrites the
LaTeX under strict rules (no new numbers, no new results, no new references); (4) recompile; (5) re-review the new version. A version that scores higher becomes the new best; a worse one is discarded (LaTeX, figures and plotting script restored). Stops when the score reaches --target or after --rounds attempts; the best-scoring version is the result and is saved after every attempt.
Everything is saved in <run>/review_rounds/. Nothing is deleted; old figures and scripts are backed up.
"""
import argparse, glob, json, os, os.path as osp, re, shutil, sys, time

ap = argparse.ArgumentParser()
ap.add_argument("idea_dir")
ap.add_argument("--rounds", type=int, default=20, help="maximum number of fix attempts (0 = review only)")
ap.add_argument("--target", type=float, default=7, help="stop as soon as the Overall review score reaches this")
ap.add_argument("--patience", type=int, default=0, help="stop after this many attempts in a row without improvement (0 = never)")
ap.add_argument("--resume", action="store_true", help="continue from the best version saved in review_rounds/")
ap.add_argument("--writer", default="ollama/ais-general")
ap.add_argument("--reviewer", default="ollama/ais-review")
ap.add_argument("--coder", default="ollama/ais-coder")
ap.add_argument("--max-pages", type=int, default=14, help="reject a revision with more total pages than this")
ap.add_argument("--no-figures", action="store_true", help="do not regenerate figures")
a = ap.parse_args()

idea_dir = osp.abspath(a.idea_dir.rstrip("/"))
os.environ["AI_SCIENTIST_ROOT"] = os.getcwd(); sys.path.insert(0, os.getcwd())
from launch_scientist_bfts import find_pdf_path_for_review
from ai_scientist.llm import create_client, get_response_from_llm
from ai_scientist.perform_llm_review import perform_review, load_paper
from ai_scientist.perform_vlm_review import perform_imgs_cap_ref_review
try:
    from ai_scientist.model_names import resolve as _mres
except Exception:
    _mres = lambda m: m
MODELS = {"writer": _mres(a.writer), "reviewer": _mres(a.reviewer), "coder": _mres(a.coder),
          "tags": {"writer": a.writer, "reviewer": a.reviewer, "coder": a.coder}}  # _MODELS_PATCH
print("models:", MODELS)
from ai_scientist.perform_icbinb_writeup import compile_latex
from ai_scientist.perform_plotting import run_aggregator_script, _fake_data_issues

LATEX = osp.join(idea_dir, "latex"); TEX = osp.join(LATEX, "template.tex")
FIG = osp.join(idea_dir, "figures"); AGG = osp.join(idea_dir, "auto_plot_aggregator.py")
OUT = osp.join(idea_dir, "review_rounds"); base_name = osp.basename(idea_dir)
os.makedirs(OUT, exist_ok=True)

def read(p): return open(p, encoding="utf-8", errors="replace").read()
def write(p, s): open(p, "w", encoding="utf-8").write(s)

# ---------------------------------------------------------------- number guard
def strip_noise(tex):
    tex = re.sub(r"(?m)(?<!\\)%.*$", "", tex)
    tex = re.sub(r"\\(?:usepackage|documentclass|bibliographystyle|bibliography|label|cite[tp]?|ref|cref|Cref|includegraphics|begin|end)\s*(?:\[[^\]]*\])?\s*\{[^}]*\}", " ", tex)
    tex = re.sub(r"\\includegraphics\s*\[[^\]]*\]", " ", tex)
    return tex
NUM = re.compile(r"(?<![\w\\.])(-?\d[\d,]*(?:\.\d+)?)")
def numbers_in(text):
    out = []
    for m in NUM.finditer(strip_noise(text)):
        tok = m.group(1).replace(",", "")
        try: out.append((float(tok), len(tok.split(".")[1]) if "." in tok else 0, m.group(1)))
        except ValueError: pass
    return out
def is_supported(v, d, allowed):
    tol = 0.5 * 10 ** (-d) + 1e-12
    for x in allowed:
        for y in (x, x * 100, x / 100, 1 - x, 100 - x, 100 * (1 - x)):
            if abs(y - v) <= tol: return True
    return False
def new_numbers(new_tex, allowed):
    bad = []
    for v, d, tok in numbers_in(new_tex):
        if d == 0 and (abs(v) < 100 or 1900 <= v <= 2035): continue
        if not is_supported(v, d, allowed) and tok not in bad: bad.append(tok)
    return bad

# ---------------------------------------------------------------- reviews
def review(pdf, rd):
    paper = load_paper(pdf); c, cm = create_client(a.reviewer)
    txt = perform_review(paper, cm, c)
    img = {}
    for _try in range(3):
        try: img = perform_imgs_cap_ref_review(c, cm, pdf); break
        except Exception as e:
            print(f"figure review failed (try {_try+1}/3):", e)
            if _try < 2: import time; time.sleep(90)
    write(osp.join(rd, "review_text.json"), json.dumps(txt, indent=2)); write(osp.join(rd, "review_img_cap_ref.json"), json.dumps(img, indent=2))
    return txt, img
def text_issues(rev):
    out = []
    for k in ("Weaknesses", "Limitations", "Questions"):
        v = rev.get(k) or []
        out += [f"[{k}] {x}" for x in (v if isinstance(v, list) else [v])]
    return out
def figure_issues(img):
    plot, cap = [], []
    for fig, d in (img or {}).items():
        if isinstance(d, dict):
            if d.get("Img_review"): plot.append(f"{fig}: {d['Img_review']}")
            for k in ("Caption_review", "Figrefs_review"):
                if d.get(k): cap.append(f"[{fig} {k}] {d[k]}")
    return plot, cap

# ---------------------------------------------------------------- model calls
def extract(text, langs):
    blocks = re.findall(r"```[ \t]*(?:%s)?[ \t]*\r?\n(.*?)```" % "|".join(langs), text or "", re.DOTALL | re.IGNORECASE)
    return max(blocks, key=len).strip() if blocks else None
WSYS = "You are a careful scientific editor and LaTeX author. You never invent data, numbers, results or references."
def revise_tex(tex, issues, allowed_note, bad=None):
    c, cm = create_client(a.writer)
    p = ("Revise the LaTeX paper below in response to the reviewers' comments.\n\nSTRICT RULES (a revision that breaks them is rejected automatically):\n"
         "1. You may rewrite wording, fix captions so they match the figures, add missing in-text references to figures, fix typos and LaTeX problems, "
         "soften or remove claims the paper does not support, and add or expand limitations and future work.\n"
         "2. You must NOT add any number, statistic, p-value, dataset size, software version or result that is not already in the paper below or in the VERIFIED NUMBERS. "
         "If a comment asks for a new experiment or analysis, do NOT invent it: say in the Limitations that it was not done.\n"
         "3. Do NOT add new references; cite only keys that already exist.\n4. Keep every figure file and its name.\n5. Never claim something the code did not do.\n\n"
         "VERIFIED NUMBERS:\n" + allowed_note[:6000] + "\n\nREVIEWER COMMENTS TO ADDRESS:\n" + "\n".join("- " + i for i in issues)[:14000] + "\n\n")
    if bad: p += "YOUR PREVIOUS ATTEMPT USED NUMBERS THAT ARE NOT ALLOWED: " + ", ".join(bad) + ". Remove or rephrase them without numbers.\n\n"
    p += "CURRENT LATEX FILE:\n```latex\n" + tex + "\n```\n\nReply with the complete revised LaTeX file in one ```latex block."
    reply, _ = get_response_from_llm(p, c, cm, WSYS, print_debug=False)
    return extract(reply, ["latex", "tex"])
def fix_figures(rd, plot_issues, agg_out_tail):
    code_old = read(AGG); backup = FIG + "_before_" + osp.basename(rd)
    if osp.exists(backup): shutil.rmtree(backup)
    shutil.copytree(FIG, backup)
    link = osp.join(idea_dir, "experiment_results"); made = False
    if not osp.exists(link):
        os.symlink(osp.join(idea_dir, "logs", "0-run", "experiment_results"), link); made = True
    try:
        c, cm = create_client(a.coder)
        p = ("You are fixing the plotting script of a research paper. Reviewers commented on the figures it produces.\nRULES:\n"
             "- Fix PRESENTATION only: titles, axis labels, legends, panel titles that do not match the content, overlapping text, units, readability, underscores in labels (use spaces).\n"
             "- Do NOT change which data are plotted unless a comment shows a plotted value is wrong. If a comment is about the science and not the presentation, leave that figure unchanged.\n"
             "- Every plotted value must come from arrays loaded with np.load from the same .npy paths the script already uses. No random numbers, no simulation, no placeholders.\n"
             "- Keep the same output file names in figures/. Keep it self-contained.\n\nREVIEWER COMMENTS ON THE FIGURES:\n" + "\n".join("- " + i for i in plot_issues)[:12000] +
             "\n\nWHAT THE SCRIPT PRINTED LAST TIME:\n" + agg_out_tail[-3000:] + "\n\nCURRENT SCRIPT:\n```python\n" + code_old + "\n```\n\nReply with the complete updated script in one ```python block.")
        reply, _ = get_response_from_llm(p, c, cm, WSYS, print_debug=False)
        code = extract(reply, ["python", "py"])
        iss = _fake_data_issues(code) if code else ["no code returned"]
        if iss: print("plot rewrite rejected:", iss[:3]); return False
        out = run_aggregator_script(code, AGG, idea_dir, "auto_plot_aggregator.py")
        ok = ("Traceback" not in out) and len(glob.glob(FIG + "/*.png")) >= len(glob.glob(backup + "/*.png"))
        if not ok:
            print("new plots failed or lost figures; restoring the old ones")
            shutil.rmtree(FIG); shutil.copytree(backup, FIG); write(AGG, code_old); return False
        return True
    finally:
        if made and osp.islink(link): os.remove(link)

def pages(pdf):
    try:
        import fitz; return len(fitz.open(pdf))
    except Exception:
        try:
            from pypdf import PdfReader; return len(PdfReader(pdf).pages)
        except Exception: return None
def build(tex_text, out_pdf):
    bak = TEX + ".round_backup"; shutil.copy2(TEX, bak); write(TEX, tex_text)
    if osp.exists(out_pdf): os.remove(out_pdf)  # _STALE_PDF_PATCH
    try: compile_latex(LATEX, out_pdf)
    except Exception as e: print("compile error:", e)
    ok = osp.exists(out_pdf) and osp.getsize(out_pdf) > 20000
    n = pages(out_pdf) if ok else None
    if ok and n is not None and n > a.max_pages: print(f"revision has {n} pages (limit {a.max_pages}); rejected"); ok = False
    if not ok: shutil.copy2(bak, TEX)
    return ok

# ---------------------------------------------------------------- main loop
agg_out = osp.join(idea_dir, "aggregator_output.txt")
facts = ""
if osp.exists(osp.join(idea_dir, "idea.md")):
    m = re.search(r"VERIFIED FACTS FROM THE RUN LOGS[^\n]*", read(osp.join(idea_dir, "idea.md")))
    facts = m.group(0) if m else ""
agg_text = read(agg_out) if osp.exists(agg_out) else ""
summ = " ".join(read(f) for f in glob.glob(osp.join(idea_dir, "logs", "0-run", "*_summary.json")))
allowed_note = (facts + "\n\nNUMBERS PRINTED BY THE PLOTTING SCRIPT:\n" + agg_text[-5000:])
extra_allowed = {v for v, d, t in numbers_in(facts + " " + agg_text + " " + summ)}

BEST_DIR = osp.join(OUT, "best"); STATE = osp.join(OUT, "state.json")
history, best, fails, attempts_done, fig_dirty = [], None, 0, 0, False

def snapshot_best(b):
    """save the best version (pdf, tex, figures, plotting script, reviews) so it survives a crash"""
    if osp.exists(BEST_DIR): shutil.rmtree(BEST_DIR)
    os.makedirs(BEST_DIR); shutil.copy2(b["pdf"], osp.join(BEST_DIR, "paper.pdf")); write(osp.join(BEST_DIR, "template.tex"), b["tex"])
    if osp.exists(FIG): shutil.copytree(FIG, osp.join(BEST_DIR, "figures"))
    if osp.exists(AGG): shutil.copy2(AGG, osp.join(BEST_DIR, "auto_plot_aggregator.py"))
    write(osp.join(BEST_DIR, "reviews.json"), json.dumps({"txt": b["txt"], "img": b["img"], "overall": b["overall"], "pdf_name": osp.basename(b["pdf"])}))
def restore_best():
    global fig_dirty
    write(TEX, best["tex"])
    if fig_dirty:
        if osp.exists(FIG): shutil.rmtree(FIG)
        if osp.exists(osp.join(BEST_DIR, "figures")): shutil.copytree(osp.join(BEST_DIR, "figures"), FIG)
        if osp.exists(osp.join(BEST_DIR, "auto_plot_aggregator.py")): shutil.copy2(osp.join(BEST_DIR, "auto_plot_aggregator.py"), AGG)
        fig_dirty = False
def save_progress():
    final_pdf = osp.join(idea_dir, f"{base_name}_FINAL_reviewed.pdf")
    shutil.copy2(best["pdf"], final_pdf)
    write(osp.join(OUT, "summary.json"), json.dumps({"models": MODELS, "history": history, "best_overall": best["overall"], "best_pdf": best["pdf"], "final_pdf": final_pdf,
                                                     "attempts_done": attempts_done, "fails_in_a_row": fails}, indent=2))
def score(txt): 
    try: return float(txt.get("Overall"))
    except (TypeError, ValueError): return None

if a.resume and osp.exists(osp.join(BEST_DIR, "reviews.json")):
    rv = json.load(open(osp.join(BEST_DIR, "reviews.json"))); st = json.load(open(osp.join(OUT, "summary.json")))
    best = {"pdf": osp.join(idea_dir, rv["pdf_name"]), "tex": read(osp.join(BEST_DIR, "template.tex")), "txt": rv["txt"], "img": rv["img"], "overall": rv["overall"]}
    if not osp.exists(best["pdf"]): shutil.copy2(osp.join(BEST_DIR, "paper.pdf"), best["pdf"])
    history, attempts_done, fails = st.get("history", []), st.get("attempts_done", 0), st.get("fails_in_a_row", 0)
    fig_dirty = True; restore_best()
    print(f"RESUMED: best so far Overall {best['overall']} after {attempts_done} attempt(s)")
else:
    cur_pdf = find_pdf_path_for_review(idea_dir); cur_tex = read(TEX)
    rd = osp.join(OUT, "round_0_baseline"); os.makedirs(rd, exist_ok=True); shutil.copy2(cur_pdf, rd); write(osp.join(rd, "template.tex"), cur_tex)
    print(f"\n===== BASELINE: reviewing {osp.basename(cur_pdf)} =====")
    txt, img = review(cur_pdf, rd)
    best = {"pdf": cur_pdf, "tex": cur_tex, "txt": txt, "img": img, "overall": score(txt)}
    history.append({"models": MODELS, "when": __import__("time").strftime("%Y-%m-%d %H:%M"), "attempt": 0, "pdf": cur_pdf, "overall": best["overall"], "decision": txt.get("Decision"), "kept": True})
    snapshot_best(best); save_progress()
    print(f"Baseline Overall score: {best['overall']}  Decision: {txt.get('Decision')}  (target {a.target})")

while attempts_done < a.rounds:
    if best["overall"] is not None and best["overall"] >= a.target: print(f"TARGET REACHED: Overall {best['overall']} >= {a.target}"); break
    if a.patience and fails >= a.patience: print(f"no improvement in {fails} attempt(s) in a row: stopping (patience {a.patience})"); break
    attempts_done += 1
    print(f"\n===== ATTEMPT {attempts_done} of {a.rounds} (best so far: {best['overall']}, target {a.target}) =====")
    restore_best()
    rd = osp.join(OUT, f"attempt_{attempts_done:02d}"); os.makedirs(rd, exist_ok=True)
    plot_issues, cap_issues = figure_issues(best["img"]); figs_changed = False
    if not a.no_figures and plot_issues:
        agg_tail = read(agg_out) if osp.exists(agg_out) else ""
        figs_changed = fix_figures(rd, plot_issues, agg_tail); fig_dirty = fig_dirty or figs_changed; print("figures regenerated:", figs_changed)
    issues = text_issues(best["txt"]) + cap_issues
    allowed = set(extra_allowed) | {v for v, d, t in numbers_in(best["tex"])}
    new_tex, bad = None, None
    for k in range(2):
        cand = revise_tex(best["tex"], issues, allowed_note, bad)
        if not cand: print("writer returned no LaTeX"); break
        bad = new_numbers(cand, allowed)
        if not bad: new_tex = cand; break
        print(f"revision used {len(bad)} number(s) not in the paper or the verified numbers: {bad[:8]}")
    if new_tex is None and not figs_changed:
        print("nothing acceptable to apply in this attempt"); fails += 1; history.append({"models": MODELS, "when": __import__("time").strftime("%Y-%m-%d %H:%M"), "attempt": attempts_done, "overall": None, "kept": False, "note": "nothing acceptable"}); save_progress(); continue
    pdf_new = osp.join(idea_dir, f"{base_name}_reviewed_a{attempts_done:02d}.pdf")
    if not build(new_tex or best["tex"], pdf_new):
        print("revision could not be built"); fails += 1; history.append({"models": MODELS, "when": __import__("time").strftime("%Y-%m-%d %H:%M"), "attempt": attempts_done, "overall": None, "kept": False, "note": "build failed"}); save_progress(); continue
    shutil.copy2(pdf_new, rd); write(osp.join(rd, "template.tex"), new_tex or best["tex"])
    txt, img = review(pdf_new, rd); sc = score(txt)
    print(f"attempt {attempts_done}: Overall {sc}  Decision: {txt.get('Decision')}")
    if sc is not None and (best["overall"] is None or sc > best["overall"]):
        best = {"pdf": pdf_new, "tex": new_tex or best["tex"], "txt": txt, "img": img, "overall": sc}
        snapshot_best(best); fig_dirty = False; fails = 0; kept = True
        print(f"  -> NEW BEST ({sc})")
    else:
        fails += 1; kept = False; print(f"  -> not better than {best['overall']}; discarded (fails in a row: {fails})")
    history.append({"models": MODELS, "when": __import__("time").strftime("%Y-%m-%d %H:%M"), "attempt": attempts_done, "pdf": pdf_new, "overall": sc, "decision": txt.get("Decision"), "kept": kept})
    save_progress()

restore_best(); save_progress()
print(f"\nDONE. Best Overall score: {best['overall']} (target {a.target}) after {attempts_done} attempt(s).\nFinal PDF: {osp.join(idea_dir, base_name + '_FINAL_reviewed.pdf')}\nEverything is saved in {OUT}")
