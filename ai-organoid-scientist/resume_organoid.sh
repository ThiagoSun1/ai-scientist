#!/usr/bin/env bash
# Resume the regulatory_wiring run at the next unfinished main stage (Stage 2), same idea, same models.
cd /path/to/work/AI-Scientist-v2 || exit 1
source ./node_env.sh
export LIT_BACKEND=pubmed ORGANOID_DATA_DIR=/path/to/work/organoid_data
RUN=$(ls -d experiments/*regulatory_wiring* | tail -1)
echo "=== $(date) resuming $RUN"
python -u launch_scientist_bfts.py --resume_dir "$RUN" \
  --load_ideas ai_scientist/ideas/liver_organoid.json --idea_idx 7 \
  --model_writeup ollama/ais-general --model_writeup_small ollama/ais-general \
  --model_citation ollama/ais-general --model_review ollama/ais-review \
  --model_agg_plots ollama/ais-coder --num_cite_rounds 5 --writeup-retries 3 --writeup-type normal
echo "=== $(date) FINISHED"
