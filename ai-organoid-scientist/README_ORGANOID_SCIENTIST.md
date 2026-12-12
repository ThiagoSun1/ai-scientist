# AI Organoid Scientist (AI-Scientist-v2, organoid version; source only)

Generated 20261212.

The upstream AI-Scientist-v2 code plus everything we built: local Ollama models (Qwen4 35B-A3B for ideas, code, judging and writing; Qwen3.8 27B for reviewing), PubMed novelty and citation search, single-cell data tooling (full HEOCA organoid atlas, HLiCA and liver tissue, raw-count checks) and GEO bulk data, an independent science reviewer that gates every experiment stage, researcher rules attached to every step, data facts for the idea generator, a guard against simulated figure data, a stop check (no results, no paper), a guarded review-and-revise loop for the paper, 'Made by' model labels in the tree pages, and fixes for empty replies, LaTeX, vision calls, idea keys and resume.

## Scripts in the repo root
- `add_data_to_atlas.py`: Tell the idea generator what data exists (single-cell PRIMARY data + bulk GEO SECONDARY data).
- `add_data_to_topic.py`: Tell the idea generator what data exists (single-cell PRIMARY data + bulk GEO SECONDARY data).
- `add_gemini.py`: Teach the pipeline the model name 'gemini-4-hydrogen' (Gemini API, free tier). Ollama models are not touched. 
- `add_gemini_vlm.py`: Let gemini-4-hydrogen review figures (ai_scientist/vlm.py). Ollama models keep working exactly as before. Idem
- `add_geo_mode.py`: Tell the AI Scientist's experiment agent about the REAL liver organoid data (GEO mode).
- `add_pubmed.py`: Add PubMed (NCBI E-utilities) literature search to AI-Scientist-v2.
- `add_sc_mode.py`: Tell the AI Scientist about the PRIMARY single-cell data (SC mode).
- `apply_all_fixes.py`: ONE-FILE FIX BUNDLE for AI-Scientist-v2 (Ollama / Qwen3 setup).
- `apply_quality_fixes.py`: Quality fixes. Idempotent. Backups: <file>.before_quality
- `backfill_made_by.py`: Add the 'Made by' box to tree pages of runs made BEFORE patch_made_by.py (new runs get it automatically).
- `bakeoff.py`: Model bake-off on the AI Scientist's real jobs, against a local Ollama server.
- `build_review_tree.py`: Build the interactive TREE page for the review-and-fix loop: the same page type as the experiment trees, with 
- `build_tree_overview.py`: Build ONE self-contained HTML page (no internet needed) showing the experiment trees of every stage of a run.
- `census_fetch.py`: Query and fetch single-cell data from CELLxGENE Census.  Run it with the sc_venv python:
- `data_facts.py`: Compute DATA FACTS from the actual single-cell files and put them into the topic file, so the idea generator o
- `extract_full_lean.py`: Memory-lean extraction of the WHOLE HEOCA atlas (all cells, no sampling) into sc/heoca_all_organoids.h5ad and
- `extract_heoca_liver.py`: Cut the liver/biliary organoid cells out of the full HEOCA atlas file (run with sc_venv python).
- `extract_hlica_liver.py`: Cut a balanced sample out of the HLiCA healthy-human-liver atlas file (run with sc_venv python).
- `extract_sc_full.py`: Sample a single-cell .h5ad down to a workable size and ADD it to SC_MANIFEST.json (existing entries are left u
- `extract_sc_generic.py`: Sample a single-cell .h5ad down to a workable size and ADD it to SC_MANIFEST.json (existing entries are left u
- `finalize_setup.py`: Finish the setup for the next run. Idempotent. Backups: <file>.before_finalize
- `finish_run.py`: Finish a run that crashed AFTER the experiments (e.g. in overall_summarize)."""
- `fix_budget.py`: Budget + timeout fixes. Idempotent. Backups: <file>.before_budget
- `fix_empty_reply.py`: Fix empty model replies in llm.py (ollama branch): bigger token cap + retry + diagnostics."""
- `fix_idea_facts.py`: Correct the numbers in the run's idea text using the values the code printed. Idempotent. Backups: <file>.befo
- `fix_latex_decode.py`: Fix UnicodeDecodeError in the writeup's LaTeX subprocess calls (decode with errors=replace)."""
- `fix_vlm_model.py`: Make the writeup use a vision model (env VLM_MODEL) for figure-description calls."""
- `geo_search.py`: Find public liver-organoid datasets in NCBI GEO (and the papers they came from).
- `inspect_new_data.py`: Read-only look inside the two new single-cell files (nothing is written or changed)."""
- `launch_scientist_bfts.py`: 
- `make_16cpu_tags.py`: Re-point the existing *-16cpu Ollama tags at newer base models.
- `make_trees_standalone.py`: Make the experiment-tree pages work offline: download the 4 library files they load from cdnjs and build them 
- `model_names.py`: Which real model is behind a model name, plus the 'Made by' box for the tree pages.
- `node_env.sh`: Fresh-node setup. Run it with:   source /path/to/work/AI-Scientist-v2/node_env.sh
- `pack_sources.py`: Pack the source code into TWO zips for GitHub. Run on the cluster (any Python 3).
- `patch_author.py`: Put the author name on every paper and remove 'Under review ... ICLR 2025' / 'double-blind review'. Idempotent
- `patch_finalize_nudge.py`: 
- `patch_geo2.py`: Second patch for prep_geo_data.py:  python patch_geo2.py prep_geo_data.py
- `patch_geo3.py`: Third patch for prep_geo_data.py:  python patch_geo3.py prep_geo_data.py
- `patch_geo4.py`: Fourth patch for prep_geo_data.py:  python patch_geo4.py prep_geo_data.py
- `patch_idea_keys.py`: _IDEA_KEYS_PATCH: ideas written with underscores (Short_Hypothesis) also get the spaced names the code expects
- `patch_latex_extract.py`: Make the 10-page writer accept any reasonable LaTeX reply (```latex, ```tex, a bare ``` block, or raw \\docume
- `patch_latex_extract2.py`: Second part of the LaTeX-extraction fix: also patch the multi-line re.search(...) calls (the reflection step).
- `patch_latex_extract_icbinb.py`: Tolerant LaTeX extraction for the 4-page (icbinb) writer, which is the one that works. Idempotent.
- `patch_latex_pass.py`: Add a 5th pdflatex pass so cross-references and citations resolve (fixes raw 'fig:baseline' labels). Idempoten
- `patch_loop_stale.py`: Fix two problems in review_fix_loop.py. Idempotent. Backup: review_fix_loop.py.before_stale
- `patch_made_by.py`: Every NEW run labels each tree node with the model that made it. Idempotent. Backups: <file>.before_madeby
- `patch_normal_writeup.py`: Fix the 8-10 page writeup call: perform_writeup() has no citations_text argument (it gathers citations itself)
- `patch_plot_guard.py`: Block fabricated data in the figure-making step. Idempotent. Backups: <file>.before_plotguard
- `patch_rawtar.py`: Add *_RAW.tar support and headerless count files to prep_geo_data.py.  Usage: python patch_rawtar.py prep_geo_
- `patch_requirements.py`: Make every experiment step (and the science reviewer) see <repo>/experiment_requirements.md. Idempotent.
- `patch_resume.py`: Add resume support to AI-Scientist-v2.
- `patch_science_review.py`: Install the science reviewer for the experiment stages. Idempotent. Backups: <file>.before_sciencereview
- `patch_stop_on_failure.py`: part 1: a stage without results must not crash the figure step
- `patch_summarize_fix.py`: Fix: ValueError: too many values to unpack (expected 4) in overall_summarize."""
- `patch_toolcall_fix.py`: Fix: 'AssertionError: function_call is empty' with Ollama/Qwen3.
- `patch_vlm_review.py`: Allow ollama/ais-review as a picture-reading (VLM) model. Idempotent. Backup: vlm.py.before_vlmreview
- `patch_writeup_api.py`: Fix stale model calls in the 10-page writer (msg= -> prompt=), then check every call in the writeup files and 
- `preflight.py`: Pre-flight check for the writeup + review stage. Run in the shell where the TeX modules are loaded."""
- `prep_geo_data.py`: Download and standardize public NCBI GEO expression datasets for the AI Scientist.
- `prep_sc_data.py`: Prepare the two PRIMARY single-cell sources for the AI Scientist.  Run it with the sc_venv python:
- `rerun_figure_review.py`: Rerun ONLY the figure/caption review of the finished paper (run from the AI-Scientist-v2 folder, with the TeX 
- `resume_organoid.sh`: !/usr/bin/env bash
- `review_fix_loop.py`: Review -> fix loop for a FINISHED paper. Run from the AI-Scientist-v2 folder with the TeX modules loaded:
- `run_all_organoid.sh`: !/usr/bin/env bash
- `run_organoid.sh`: !/bin/bash
- `sc_discover.py`: READ-ONLY look at what CELLxGENE Census and the HEOCA organoid atlas contain for liver. No big downloads.
- `science_review.py`: Science reviewer for the experiment stages (goes into ai_scientist/treesearch/science_review.py).
- `set_coder.py`: Switch which model writes code. The local Qwen coder (ollama/ais-coder) is never removed, so you can always sw
- `switch_to_qwen4.sh`: !/usr/bin/env bash
- `test_prompt_role.py`: Does the model stop after a few tokens when the prompt is a lone SYSTEM message?
- `test_science_review.py`: Live test of the science reviewer on a REAL finished node (nothing is changed in the run).

## Large files left out (over 2.0 MB)
- docs/logo_v1.png

NOTE ON LICENSE AND ATTRIBUTION: this code is built on SakanaAI/AI-Scientist-v2 and keeps its LICENSE; check that licence's terms before publishing or redistributing a modified copy, keep the original copyright and licence files, and say clearly what you changed.
NOTE ON PATHS: scripts use the author's cluster paths (/path/to/work/..., /path/to/output/...); change them for your system.
NOT INCLUDED: data, model weights, experiment outputs, virtual environments, API keys.

## Paths
Cluster paths and the username were replaced by placeholders (`/path/to/work`, `/path/to/output`, `USER`) in this copy. Edit them for your system.
