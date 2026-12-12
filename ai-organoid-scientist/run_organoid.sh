#!/bin/bash
# Liver-organoid AI Scientist runner.
#   bash run_organoid.sh check            # verify the environment, change nothing
#   bash run_organoid.sh ideate           # generate ideas (PubMed novelty check)
#   bash run_organoid.sh launch <idx>     # run the full pipeline for idea number <idx> (0-based)
# Run `module load tex/2024 libpoppler/22.12.0` in your shell first (modules cannot be loaded from inside a script).
set -eo pipefail

REPO=/path/to/work/AI-Scientist-v2
DATA=/path/to/work/organoid_data
TOPIC=ai_scientist/ideas/organoid_atlas.md
IDEAS=ai_scientist/ideas/organoid_atlas.json
MODEL=ollama/ais-general
CODER=ollama/ais-coder

source /path/to/work/agent_venv/bin/activate
export no_proxy=localhost,127.0.0.1,::1 NO_PROXY=localhost,127.0.0.1,::1
export PATH=/path/to/work/ollama_v0.40.21/bin:$PATH
export OLLAMA_API_KEY=ollama OPENAI_API_KEY=ollama
export VLM_MODEL=ollama/qwen3-vl-16cpu LIT_BACKEND=pubmed ORGANOID_DATA_DIR=$DATA
[ -f "$HOME/.config/ai-scientist/keys.sh" ] && source "$HOME/.config/ai-scientist/keys.sh"
export HF_TOKEN S2_API_KEY NCBI_API_KEY NCBI_EMAIL 2>/dev/null || true
cd "$REPO"

ok=1
need() { if ! eval "$2" >/dev/null 2>&1; then echo "  [MISSING] $1"; ok=0; else echo "  [ok]      $1"; fi; }
echo "== environment check =="
need "Ollama answering on :11434"          "curl --noproxy '*' -s -m 5 http://127.0.0.1:11434/api/tags"
need "GPU visible (nvidia-smi)"            "nvidia-smi"
need "pdflatex  (run: module load tex/2024)"            "which pdflatex"
need "pdftotext (run: module load libpoppler/22.12.0)"  "which pdftotext"
need "chktex"                              "which chktex"
need "PubMed tool installed (run add_pubmed.py)"        "test -f ai_scientist/tools/pubmed.py"
need "GEO goals patch applied (run add_geo_mode.py)"    "grep -q _GEO_GOALS_PATCH ai_scientist/treesearch/agent_manager.py"
need "empty-reply fix applied"             "grep -q _EMPTY_REPLY_PATCH ai_scientist/llm.py"
need "user-role fix applied (apply_all_fixes.py)"       "grep -q _USER_ROLE_PATCH ai_scientist/treesearch/backend/backend_openai.py"
need "VLM model patch applied"             "grep -q _VLM_MODEL_PATCH ai_scientist/vlm.py"
need "topic file $TOPIC"                   "test -f $TOPIC"
need "anndata + scanpy in this environment (pip install anndata scanpy)" "python -c 'import anndata, scanpy'"
[ "$1" = "launch" ] && need "single-cell data prepared: $DATA/SC_MANIFEST.json (run prep_sc_data.py --fetch in sc_venv)" "test -f $DATA/SC_MANIFEST.json"
need "S2_API_KEY set (optional)"           "test -n \"\$S2_API_KEY\""
[ "$1" = "launch" ] && need "real data prepared: $DATA/MANIFEST.json (run prep_geo_data.py)" "test -f $DATA/MANIFEST.json"
[ "$1" = "launch" ] && need "ideas file $IDEAS (run ideate first)" "test -f $IDEAS"
if [ $ok -eq 0 ]; then echo; echo "Fix the [MISSING] items above, then run again."; exit 1; fi
echo "== all good =="

case "$1" in
  check) ;;
  ideate)
    python -u ai_scientist/perform_ideation_temp_free.py --workshop-file "$TOPIC" --model "$MODEL" \
      --max-num-generations 5 --num-reflections 5
    echo; echo "Ideas saved to $IDEAS. List their titles with:"
    echo "  python -c \"import json;[print(i,d['Name'],'|',d['Title']) for i,d in enumerate(json.load(open('$IDEAS')))]\""
    ;;
  launch)
    IDX=${2:?"give the idea number, e.g.: bash run_organoid.sh launch 0"}
    python -u launch_scientist_bfts.py --load_ideas "$IDEAS" --idea_idx "$IDX" \
      --model_writeup $MODEL --model_writeup_small $MODEL --model_citation $MODEL \
      --model_review ollama/ais-review --model_agg_plots $CODER --num_cite_rounds 5 --writeup-retries 3 --writeup-type normal
    ;;
  *) echo "usage: bash run_organoid.sh check | ideate | launch <idx>"; exit 2 ;;
esac
