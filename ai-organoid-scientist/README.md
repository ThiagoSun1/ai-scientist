# AI Organoid Scientist

## Run on a configured Linux node

The supplied Bash scripts were written for a cluster environment. From the repository root, create a Python environment inside this project or use the environment on your cluster.

```bash
cd ai-organoid-scientist
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt -r requirements_extra.txt
```

Before launch, install Ollama and TeX with `pdflatex`. Update the checkout, virtual environment, model, data, output, and TeX paths in the shell scripts for your node. Prepare the atlas data using [data_prep/](data_prep/) and check that the configured data directory contains `SC_MANIFEST.json` with a `heoca_all_organoids` entry pointing to an existing file. The full run updates the local topic and generates ideas.

```bash
bash setup_models.sh
source node_env.sh
bash run_organoid.sh check
set -o pipefail
bash run_all_organoid.sh 2>&1 | tee run.log
```

Check the preflight output before starting the full run. For a staged run, use `bash run_organoid.sh ideate` followed by `bash run_organoid.sh launch 0`, replacing `0` with the desired idea index. Use the configured output directory and `run.log` when reviewing the results.


An extended version of [SakanaAI's AI Scientist-v2](https://github.com/SakanaAI/AI-Scientist-v2) that runs entirely on local
open-weight models and is adapted to single-cell organoid biology. Given a research topic and prepared data, it proposes ideas,
writes and runs analysis code over a staged tree search, writes a LaTeX paper and reviews it.

All credit for the underlying system belongs to the AI Scientist-v2 authors; see `NOTICE.md`, `LICENSE` and `README_UPSTREAM.md`.

> **Status:** research prototype. Generated analyses and papers must be checked by a person against the run logs before use.
> The additions below are checks, not guarantees, and have not yet been shown to improve paper quality.

## What this version adds

| Addition | What it does |
|---|---|
| Local models (Ollama) | Qwen4 35B-A3B writes ideas, code and the paper and judges each attempt; Qwen3.8 27B reviews. No API costs. |
| Science reviewer per stage | Before an experiment stage may finish, an independent model checks the best attempt for missing controls, mismatched comparisons, pooled data, invalid statistics and invented numbers; required fixes go back to the coder (up to 3 extra attempts, then open problems are logged). `ai_scientist/treesearch/science_review.py`, settings in `science_review.json`. |
| Researcher rules | `experiment_requirements.md` is attached to every experiment step and checked by the reviewer (matched cell classes, organ vs study, nulls, raw-count checks, known coding pitfalls). |
| Data-aware ideation | `data_facts.py` computes facts from the real files (cells per class and study, donors, impossible analyses) and adds them to the topic, so ideas fit the data. PubMed is used for novelty and citations. |
| Single-cell data tooling | `data_prep/`: sampling or memory-lean extraction of CELLxGENE atlases with raw-count checks, GEO bulk preparation. |
| Guards | Plot guard (no random or simulated figure data), stop check (no working experiment, no paper), number guard in the paper revision loop. |
| Paper review loop | `review_fix_loop.py`: review, revise, review again; a revision is kept only if the score improves. |
| Run inspection | `tools/`: offline tree pages, a review tree page, an overview page, and a "Made by" box naming the model behind each node. |

## Quick start

1. Install the Python requirements: `pip install -r requirements.txt -r requirements_extra.txt`, plus a TeX distribution with `pdflatex`.
2. Install [Ollama](https://ollama.com) and create the model tags: `bash setup_models.sh` (needs `qwen4:35b-a3b` and `qwen3.8:27b`, about 53 GB).
3. Put API keys you use (NCBI, optional) in `~/.config/ai-scientist/keys.sh` (see `keys.example.sh`); never commit that file.
4. Replace the placeholder paths (`/path/to/work`, `/path/to/output`) in `node_env.sh`, `run_organoid.sh`, `run_all_organoid.sh` and the
   `data_prep/` scripts with your own.
5. Prepare data (see `data_prep/`), then run everything in the foreground:
   `source node_env.sh && bash run_all_organoid.sh 2>&1 | tee run.log`

The research topic is `ai_scientist/ideas/organoid_atlas.md`; the earlier liver topic is `ai_scientist/ideas/liver_organoid.md`.
Run settings are in `bfts_config.yaml` (30 attempts per stage, buggy attempts always repaired, `num_workers` 1 for a 128 GB job).

## Layout

| Path | Contents |
|---|---|
| `ai_scientist/` | the pipeline (upstream code with our changes) |
| `run_all_organoid.sh`, `run_organoid.sh`, `resume_organoid.sh`, `node_env.sh` | running the pipeline |
| `launch_scientist_bfts.py`, `finish_run.py`, `review_fix_loop.py` | pipeline entry points |
| `experiment_requirements.md`, `science_review.json`, `bfts_config.yaml` | rules and settings |
| `data_prep/` | data download, extraction and description scripts |
| `tools/` | inspecting and packaging runs |
| `patches/` | the scripts that made our changes; **already applied** to this code, kept as a record |
| `examples/` | the liver version of the requirements |

## Data

Not included. The project used CELLxGENE atlases (the Human Endoderm-derived Organoid Cell Atlas and the HLiCA healthy liver atlas),
lab-provided liver files and five GEO bulk datasets; cite the original datasets if you use them.
