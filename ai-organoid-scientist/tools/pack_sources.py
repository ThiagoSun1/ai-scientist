#!/usr/bin/env python3
"""Pack the source code into TWO zips for GitHub. Run on the cluster (any Python 3).
  ZIP 1 'AI computer scientist' = our very first project: full source with the local Ollama models and the early fixes, WITHOUT the organoid work.
  ZIP 2 'AI organoid scientist' = the entire current version: upgraded models, organoid/single-cell data tooling, every patch.
Zip 1 is rebuilt from the current repo: files changed during the organoid work are replaced by their OLDEST organoid-era backup (.before_*
saved by the patch scripts; 'organoid-era' = backup made on/after --cutoff), and organoid-only files are left out.
    python pack_sources.py --list                  # show the backup timeline and files that need a decision (no zips written)
    python pack_sources.py                         # build both zips
    python pack_sources.py --cutoff 2026-11-29     # date the organoid work began (default shown below)
Leaves out data, models, experiments, venvs, caches, backups, logs, archives and files over --max-mb, skips symlinks, and
REFUSES to build if something looks like an API key or token (use --skip-flagged to leave those files out instead).
"""
import argparse, datetime, os, os.path as osp, re, sys, time, zipfile

ap = argparse.ArgumentParser()
ap.add_argument("--repo", default="/path/to/work/AI-Scientist-v2")
ap.add_argument("--out", default="/path/to/output/exports")
ap.add_argument("--cutoff", default="2026-11-29", help="YYYY-MM-DD: the day the organoid work began")
ap.add_argument("--max-mb", type=float, default=2.0)
ap.add_argument("--list", action="store_true")
ap.add_argument("--skip-flagged", action="store_true")
ap.add_argument("--keep-paths", action="store_true", help="do NOT replace cluster paths / username with placeholders in the zipped copies")
ap.add_argument("--phase1-suffix", default="resume", help="comma list of .before_<name> backups that belong to the FIRST project even if made after the cutoff")
a = ap.parse_args()
repo = osp.abspath(a.repo)
cut = time.mktime(datetime.datetime.strptime(a.cutoff, "%Y-%m-%d").timetuple())
stamp = datetime.date.today().strftime("%Y%m%d")
fmt = lambda t: time.strftime("%Y-%m-%d %H:%M", time.localtime(t))
P1 = set(x.strip() for x in a.phase1_suffix.split(",") if x.strip())

SKIP_DIRS = {"experiments", "organoid_data", ".git", "__pycache__", ".ipynb_checkpoints", "node_modules", "venv", ".venv", "review_rounds",
             "wandb", "results", "workspace", "workspaces", "logs", ".cache", "previous_attempt"}
SKIP_EXT = (".pyc", ".log", ".npy", ".npz", ".h5ad", ".pkl", ".pt", ".pth", ".safetensors", ".gguf", ".zip", ".tar", ".gz", ".zst", ".pdf", ".bin", ".ckpt")
SKIP_SUBSTR = (".before_", ".round_backup", ".OLD_do_not_run")
ORGANOID_ONLY = {"add_data_to_topic.py", "add_geo_mode.py", "add_pubmed.py", "add_sc_mode.py", "apply_quality_fixes.py", "bakeoff.py", "census_fetch.py",
    "finalize_setup.py", "fix_budget.py", "fix_idea_facts.py", "geo_search.py", "node_env.sh", "pack_sources.py", "patch_geo2.py", "patch_geo3.py", "patch_geo4.py",
    "patch_latex_extract.py", "patch_latex_extract2.py", "patch_latex_extract_icbinb.py", "patch_latex_pass.py", "patch_normal_writeup.py", "patch_plot_guard.py",
    "patch_rawtar.py", "patch_vlm_review.py", "patch_writeup_api.py", "preflight.py", "prep_geo_data.py", "prep_sc_data.py", "rerun_figure_review.py",
    "resume_organoid.sh", "review_fix_loop.py", "run_all_organoid.sh", "run_organoid.sh", "sc_discover.py", "set_models.py", "switch_to_qwen4.sh", "paper_audit.md",
    # added 2026-12-08 .. 12-12
    "add_gemini.py", "add_gemini_vlm.py", "set_coder.py", "patch_loop_stale.py", "patch_author.py", "patch_made_by.py", "backfill_made_by.py",
    "build_review_tree.py", "build_tree_overview.py", "make_trees_standalone.py", "fix_tree_pages.py", "model_names.py", "add_model_labels.py",
    "patch_science_review.py", "science_review.py", "test_science_review.py", "science_review.json", "patch_requirements.py",
    "experiment_requirements.md", "experiment_requirements_atlas.md", "experiment_requirements_liver.md", "data_facts.py",
    "extract_sc_generic.py", "extract_sc_full.py", "extract_full_lean.py", "add_data_to_atlas.py", "organoid_atlas.md", "patch_idea_keys.py",
    "patch_stop_on_failure.py", "patch_finalize_nudge.py", "tag_history.json", "pack_sources.py"}
ORGANOID_PATTERNS = (r"^ai_scientist/tools/pubmed\.py$", r"^ai_scientist/ideas/liver_organoid\.", r"^ai_scientist/ideas/.*organoid.*",
                     r"^ai_scientist/ideas/data_facts\.md$", r"^ai_scientist/treesearch/science_review\.py$", r"^ai_scientist/model_names\.py$")
SECRETS = [re.compile(p) for p in (r"hf_[A-Za-z0-9]{20,}", r"sk-[A-Za-z0-9_\-]{20,}", r"ghp_[A-Za-z0-9]{30,}", r"AIza[0-9A-Za-z_\-]{30,}",
           r"(?i)(?:NCBI_API_KEY|S2_API_KEY|HF_TOKEN|API[_-]?KEY|SECRET|PASSWORD)\s*[:=]\s*[\"']?[A-Za-z0-9_\-]{20,}[\"']?")]
SECRET_OK = re.compile(r"(?i)(ollama|os\.environ|getenv|\$\{?[A-Z_]+|example|your[_-]?key|your_|_here\b|<your|xxxx)")

FIRST_PROJECT = {"apply_all_fixes.py", "fix_empty_reply.py", "fix_latex_decode.py", "fix_vlm_model.py", "patch_toolcall_fix.py", "patch_extraction_fix.py",
                 "patch_summarize_fix.py", "patch_resume.py", "finish_run.py", "make_16cpu_tags.py", "test_prompt_role.py"}
def is_org_only(rel): return rel in ORGANOID_ONLY or any(re.search(p, rel) for p in ORGANOID_PATTERNS)
def walk():
    files, big, backups = [], [], {}
    for dp, dn, fn in os.walk(repo, followlinks=False):
        dn[:] = [d for d in dn if d not in SKIP_DIRS and not osp.islink(osp.join(dp, d))]
        for f in fn:
            p = osp.join(dp, f); rel = osp.relpath(p, repo)
            m = re.match(r"(.+)\.before_([A-Za-z0-9_]+)$", f)
            if m:
                backups.setdefault(osp.relpath(osp.join(dp, m.group(1)), repo), []).append((osp.getctime(p), m.group(2), p)); continue
            if osp.islink(p) or f.lower().endswith(SKIP_EXT) or any(s in f for s in SKIP_SUBSTR): continue
            if osp.getsize(p) > a.max_mb * 1e6: big.append(rel); continue
            files.append(rel)
    return sorted(files), big, backups
files, big, backups = walk()

# decide the 'original' version of every file
orig_entries, reverted, org_excluded, unbacked, kept_untouched = [], [], [], [], 0
for rel in files:
    if is_org_only(rel): org_excluded.append(rel); continue
    if "/" not in rel and rel not in FIRST_PROJECT and not backups.get(rel) and osp.getmtime(osp.join(repo, rel)) >= cut and rel.endswith((".py", ".sh", ".md")):
        org_excluded.append(rel); continue   # a root-level script created after the cutoff = organoid work
    org_bk = sorted(b for b in backups.get(rel, []) if b[0] >= cut and b[1] not in P1)
    if org_bk:
        ts, suf, p = org_bk[0]; orig_entries.append((rel, p)); reverted.append((rel, suf, fmt(ts)))
    else:
        src = osp.join(repo, rel)
        if osp.getmtime(src) >= cut: unbacked.append((rel, fmt(osp.getmtime(src))))
        orig_entries.append((rel, src))

if a.list:
    print(f"CUTOFF {a.cutoff}.  Backups found ({sum(len(v) for v in backups.values())}), oldest first:")
    for ts, suf, p in sorted((b for v in backups.values() for b in v)): print(f"  made {fmt(ts)}  .before_{suf:18s} {osp.relpath(p, repo)}")
    print(f"\nFiles changed after the cutoff WITHOUT any backup (they may contain organoid changes; they will be included in the 'original' zip as they are):")
    for r, t in unbacked: print(f"  {t}  {r}")
    print(f"\nWould be reverted to an older version in the original zip: {len(reverted)}; organoid-only files left out of it: {len(org_excluded)}")
    sys.exit(0)

def scan(rel, src):
    hits = []
    try: lines = open(src, encoding="utf-8").read().splitlines()
    except (UnicodeDecodeError, OSError): return hits
    for i, ln in enumerate(lines, 1):
        for rx in SECRETS:
            m = rx.search(ln)
            if m and not SECRET_OK.search(ln): hits.append((rel, i, m.group(0)[:6] + "...(masked)"))
    return hits
cur_entries = [(f, osp.join(repo, f)) for f in files]
flagged = [h for r, s in cur_entries + orig_entries for h in scan(r, s)]
if flagged:
    print("POSSIBLE SECRETS FOUND (values masked):")
    for r, i, v in sorted(set(flagged)): print(f"  {r}:{i}  {v}")
    if not a.skip_flagged:
        sys.exit("\nNothing was built. Remove the secret from those files (keys belong in ~/.config/ai-scientist/keys.sh), or re-run with --skip-flagged.")
    bad = {h[0] for h in flagged}; cur_entries = [e for e in cur_entries if e[0] not in bad]; orig_entries = [e for e in orig_entries if e[0] not in bad]
    print(f"  --skip-flagged: {len(bad)} file(s) left out")

def first_doc_line(src):
    try:
        t = open(src, encoding="utf-8").read(1500); m = re.search(r'"""\s*(.+)', t) or re.search(r"^#\s*(?!/)(.+)", t, re.M)
        return m.group(1).strip()[:110] if m else ""
    except Exception: return ""
LIC = ("NOTE ON LICENSE AND ATTRIBUTION: this code is built on SakanaAI/AI-Scientist-v2 and keeps its LICENSE; check that licence's terms before publishing "
       "or redistributing a modified copy, keep the original copyright and licence files, and say clearly what you changed.\n"
       "NOTE ON PATHS: scripts use the author's cluster paths (/path/to/work/..., /path/to/output/...); change them for your system.\n"
       "NOT INCLUDED: data, model weights, experiment outputs, virtual environments, API keys.\n")
GITIGNORE = ("# data, outputs and environments (never commit these)\nexperiments/\norganoid_data/\nreview_rounds/\nprevious_attempt/\n*.h5ad\n*.npy\n*.npz\n*.pkl\n*.pt\n*.pth\n"
             "*.safetensors\n*.gguf\n*.zip\n*.tar\n*.tar.gz\n*.zst\n*.log\n*.before_*\n*.round_backup\n*.OLD_do_not_run\n__pycache__/\n*.pyc\n.cache/\nvenv/\n.venv/\n"
             "*_venv/\n# secrets\nkeys.sh\n.env\n*.key\n")
NOTICE = ("# Notice\n\nThis repository is derived from [SakanaAI/AI-Scientist-v2](https://github.com/SakanaAI/AI-Scientist-v2). All credit for the original system belongs to its authors.\n\n"
          "- The upstream `LICENSE` is kept unchanged. Read its terms before publishing or redistributing this modified copy, and comply with them (for example keep the copyright and licence notices and describe what was changed).\n"
          "- The changes in this repository are described in the README_*.md file.\n- No data, model weights, API keys or experiment outputs are included.\n- AI-generated text must be reviewed by a human; see the README for known limitations.\n")
PATH_SUBS = [("/path/to/work", "/path/to/work"), ("/path/to/work", "/path/to/work"), ("/home/USER", "/home/USER"), ("/path/to/output", "/path/to/output"),
             ("/path/to/project", "/path/to/project"), ("user@example.com", "user@example.com"), ("USER", "USER")]
TEXT_EXT = (".py", ".sh", ".md", ".yaml", ".yml", ".txt", ".json", ".bib", ".tex", ".cfg", ".toml", ".ini")
def rewrite(data, arc):
    if a.keep_paths or not arc.lower().endswith(TEXT_EXT): return data
    try: t = data.decode("utf-8")
    except UnicodeDecodeError: return data
    for x, y in PATH_SUBS: t = t.replace(x, y)
    return t.encode("utf-8")
def write_zip(name, entries, readme, readme_name):
    os.makedirs(a.out, exist_ok=True); path = osp.join(a.out, name); have = {arc for arc, _ in entries}
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for arc, src in entries: z.writestr(arc, rewrite(open(src, "rb").read(), arc))
        z.writestr(readme_name, readme + ("" if a.keep_paths else "\n## Paths\nCluster paths and the username were replaced by placeholders (`/path/to/work`, `/path/to/output`, `USER`) in this copy. Edit them for your system.\n"))
        z.writestr("NOTICE.md", NOTICE)
        if ".gitignore" not in have: z.writestr(".gitignore", GITIGNORE)
    print(f"[ok] {path}  ({osp.getsize(path)/1e6:.1f} MB, {len(entries)} files)")

top_o = [(f, s) for f, s in cur_entries if "/" not in f and f.endswith((".py", ".sh"))]
write_zip(f"ai_organoid_scientist_current_{stamp}.zip", cur_entries,
  "# AI Organoid Scientist (AI-Scientist-v2, organoid version; source only)\n\nGenerated " + stamp + ".\n\nThe upstream AI-Scientist-v2 code plus everything we built: "
  "local Ollama models (Qwen4 35B-A3B for ideas, code, judging and writing; Qwen3.8 27B for reviewing), PubMed novelty and citation search, single-cell data tooling "
  "(full HEOCA organoid atlas, HLiCA and liver tissue, raw-count checks) and GEO bulk data, an independent science reviewer that gates every experiment stage, "
  "researcher rules attached to every step, data facts for the idea generator, a guard against simulated figure data, a stop check (no results, no paper), "
  "a guarded review-and-revise loop for the paper, 'Made by' model labels in the tree pages, and fixes for empty replies, LaTeX, vision calls, idea keys and resume.\n\n## Scripts in the repo root\n" +
  "\n".join(f"- `{f}`: {first_doc_line(s)}" for f, s in top_o) + "\n\n## Large files left out (over " + str(a.max_mb) + " MB)\n" + ("\n".join("- " + b for b in big) if big else "none") + "\n\n" + LIC, "README_ORGANOID_SCIENTIST.md")
top_f = [(f, s) for f, s in orig_entries if "/" not in f and f.endswith((".py", ".sh"))]
write_zip(f"ai_computer_scientist_original_{stamp}.zip", orig_entries,
  "# AI Computer Scientist (AI-Scientist-v2, first project: machine-learning topics on local Ollama models, early fixes; source only)\n\nGenerated " + stamp + " by reverting the organoid-era changes (cutoff " + a.cutoff + ").\n\n"
  "The first project (hierarchical attention interactions) ran on local Ollama Qwen models with fixes for tool calls, empty replies, extraction, summaries, LaTeX, vision "
  "and resume. No PubMed, GEO or single-cell tooling, no Qwen4.\n\n## Files restored to their pre-organoid version (" + str(len(reverted)) + ")\n" +
  "\n".join(f"- `{r}` (from .before_{s}, made {t})" for r, s, t in reverted) + "\n\n## Changed after the cutoff with no backup (check these by hand; may still contain organoid changes)\n" +
  ("\n".join(f"- `{r}`" for r, t in unbacked) if unbacked else "none") + "\n\n## Scripts in the repo root\n" + "\n".join(f"- `{f}`: {first_doc_line(s)}" for f, s in top_f) + "\n\n" + LIC, "README_COMPUTER_SCIENTIST.md")
print(f"\nOriginal zip: {len(reverted)} file(s) reverted, {len(org_excluded)} organoid-only file(s) left out, {len(unbacked)} file(s) to check by hand (see its README).")
