# AI Computer Scientist (AI-Scientist-v2, first project: machine-learning topics on local Ollama models, early fixes; source only)

Generated 20261212 by reverting the organoid-era changes (cutoff 2026-11-29).

The first project (hierarchical attention interactions) ran on local Ollama Qwen models with fixes for tool calls, empty replies, extraction, summaries, LaTeX, vision and resume. No PubMed, GEO or single-cell tooling, no Qwen4.

## Files restored to their pre-organoid version (24)
- `ai_scientist/blank_icbinb_latex/iclr2025.sty` (from .before_author, made 2026-12-07 12:30)
- `ai_scientist/blank_icbinb_latex/template.tex` (from .before_author, made 2026-12-07 12:30)
- `ai_scientist/llm.py` (from .before_emptyfix, made 2026-11-29 12:46)
- `ai_scientist/perform_icbinb_writeup.py` (from .before_timeout, made 2026-11-29 12:36)
- `ai_scientist/perform_ideation_temp_free.py` (PubMed switch removed by hand: uses Semantic Scholar as in the first project)
- `ai_scientist/perform_plotting.py` (from .before_plotguard, made 2026-12-05 10:32)
- `ai_scientist/perform_writeup.py` (from .before_decodefix, made 2026-11-29 12:43)
- `ai_scientist/treesearch/agent_manager.py` (from .before_geomode, made 2026-12-01 15:53)
- `ai_scientist/treesearch/backend/backend_openai.py` (from .before_allfixes, made 2026-11-29 10:28)
- `ai_scientist/treesearch/log_summarization.py` (from .before_allfixes, made 2026-11-29 10:28)
- `ai_scientist/treesearch/parallel_agent.py` (from .before_allfixes, made 2026-11-29 10:28)
- `ai_scientist/treesearch/utils/tree_export.py` (from .before_madeby, made 2026-12-09 09:11)
- `ai_scientist/treesearch/utils/viz_templates/template.js` (from .before_madeby, made 2026-12-09 09:11)
- `ai_scientist/vlm.py` (from .before_vlmfix, made 2026-11-29 12:55)
- `bfts_config.yaml` (from .before_allfixes, made 2026-11-29 10:28)
- `finish_run.py` (from .before_plotguard, made 2026-12-05 10:32)
- `launch_scientist_bfts.py` (from .before_plotguard, made 2026-12-05 10:32)

## Changed after the cutoff with no backup (check these by hand; may still contain organoid changes)
- `ai_scientist/treesearch/perform_experiments_bfts_with_agentmanager.py`
- `apply_all_fixes.py`
- `fix_empty_reply.py`
- `fix_latex_decode.py`
- `fix_vlm_model.py`
- `make_16cpu_tags.py`
- `patch_resume.py`
- `patch_summarize_fix.py`
- `test_prompt_role.py`

## Scripts in the repo root
- `apply_all_fixes.py`: ONE-FILE FIX BUNDLE for AI-Scientist-v2 (Ollama / Qwen3 setup).
- `finish_run.py`: Finish a run that crashed AFTER the experiments (e.g. in overall_summarize)."""
- `fix_empty_reply.py`: Fix empty model replies in llm.py (ollama branch): bigger token cap + retry + diagnostics."""
- `fix_latex_decode.py`: Fix UnicodeDecodeError in the writeup's LaTeX subprocess calls (decode with errors=replace)."""
- `fix_vlm_model.py`: Make the writeup use a vision model (env VLM_MODEL) for figure-description calls."""
- `launch_scientist_bfts.py`: 
- `make_16cpu_tags.py`: Re-point the existing *-16cpu Ollama tags at newer base models.
- `patch_resume.py`: Add resume support to AI-Scientist-v2.
- `patch_summarize_fix.py`: Fix: ValueError: too many values to unpack (expected 4) in overall_summarize."""
- `patch_toolcall_fix.py`: Fix: 'AssertionError: function_call is empty' with Ollama/Qwen3.
- `test_prompt_role.py`: Does the model stop after a few tokens when the prompt is a lone SYSTEM message?

NOTE ON LICENSE AND ATTRIBUTION: this code is built on SakanaAI/AI-Scientist-v2 and keeps its LICENSE; check that licence's terms before publishing or redistributing a modified copy, keep the original copyright and licence files, and say clearly what you changed.
NOTE ON PATHS: scripts use the author's cluster paths (/path/to/work/..., /path/to/output/...); change them for your system.
NOT INCLUDED: data, model weights, experiment outputs, virtual environments, API keys.

## Paths
Cluster paths and the username were replaced by placeholders (`/path/to/work`, `/path/to/output`, `USER`) in this copy. Edit them for your system.
