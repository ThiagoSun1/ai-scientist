# AI Computer Scientist (AI Scientist-v2 on local models)

## Run a bundled example

Run these commands in Bash from the repository root. Install Python, Ollama, and a TeX distribution that provides `pdflatex` for paper generation.

```bash
cd ai-computer-scientist
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
ollama list
```

Start Ollama if needed. The supplied config expects the local tags `qwen3-16cpu`, `qwen3-coder-16cpu`, and `qwen3-vl-16cpu`. Those are aliases used by this project. Use your installed equivalents by updating the model names in [bfts_config.yaml](bfts_config.yaml) and the command below. Set `S2_API_KEY` locally if your Semantic Scholar calls require it.

```bash
export OPENAI_API_KEY=ollama
export VLM_MODEL=ollama/qwen3-vl-16cpu
python launch_scientist_bfts.py \
  --load_ideas ai_scientist/ideas/my_topic.json \
  --idea_idx 0 \
  --model_agg_plots ollama/qwen3-16cpu \
  --model_writeup ollama/qwen3-16cpu \
  --model_writeup_small ollama/qwen3-16cpu \
  --model_citation ollama/qwen3-16cpu \
  --model_review ollama/qwen3-16cpu
```

The launcher selects the first idea in the bundled JSON and writes run artifacts under `experiments/`. Review the topic and any data it expects before launching. For a new topic, see the ideation instructions in [README_UPSTREAM.md](README_UPSTREAM.md).


[SakanaAI's AI Scientist-v2](https://github.com/SakanaAI/AI-Scientist-v2) set up to run on local open-weight models through
[Ollama](https://ollama.com) for machine-learning research topics, with fixes needed to make that work. This is the version used
for our first project (hierarchical attention interactions), before any biology-specific changes.

All credit for the underlying system belongs to the AI Scientist-v2 authors; see `NOTICE.md`, `LICENSE` and `README_UPSTREAM.md`.

> **Status:** research prototype. Generated papers must be checked by a person against the run logs.

## Changes from the original

- Local Ollama models instead of cloud APIs (`ollama/<model>` names in `ai_scientist/llm.py`, `ai_scientist/vlm.py`,
  `ai_scientist/treesearch/backend/backend_openai.py`, `bfts_config.yaml`).
- Fixes for local models: tool calls returned as text, empty replies from reasoning models, LaTeX decoding, the vision-model
  path, experiment summaries, and resuming a run at a stage boundary (`finish_run.py`).
- The scripts that made these changes are in `patches/`; they are **already applied** to this code and kept as a record.

## Quick start

1. `pip install -r requirements.txt`, plus a TeX distribution with `pdflatex`.
2. Install Ollama and pull the models named in `bfts_config.yaml`.
3. Set `S2_API_KEY` if you use Semantic Scholar for novelty checks (keep keys outside the repo).
4. Follow `README_UPSTREAM.md` for ideation and `launch_scientist_bfts.py`, using `ollama/...` model names.
