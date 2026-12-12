# Fresh-node setup. Run it with:   source /path/to/work/AI-Scientist-v2/node_env.sh
[ -f /path/to/work/paths.sh ] && source /path/to/work/paths.sh
# (it must be *sourced*, not run with bash, so the modules and variables stay in your shell)
module load tex/2024 libpoppler/22.12.0 >/dev/null 2>&1
source /path/to/work/agent_venv/bin/activate
export no_proxy=localhost,127.0.0.1,::1 NO_PROXY=localhost,127.0.0.1,::1
export PATH=/path/to/work/ollama_v0.40.21/bin:$PATH
export OLLAMA_MODELS=/path/to/work/ollama_models
export OLLAMA_NUM_PARALLEL=${OLLAMA_NUM_PARALLEL:-2} OLLAMA_MAX_LOADED_MODELS=${OLLAMA_MAX_LOADED_MODELS:-3} OLLAMA_KEEP_ALIVE=${OLLAMA_KEEP_ALIVE:-24h}
[ -f "$HOME/.config/ai-scientist/keys.sh" ] && source "$HOME/.config/ai-scientist/keys.sh"
export OLLAMA_API_KEY=ollama OPENAI_API_KEY=ollama
export VLM_MODEL=${VLM_MODEL:-ollama/ais-general} LIT_BACKEND=pubmed ORGANOID_DATA_DIR=/path/to/work/organoid_data
cd /path/to/work/AI-Scientist-v2
echo "== node: $(hostname)"
if command -v nvidia-smi >/dev/null 2>&1; then nvidia-smi --query-gpu=name,memory.total,memory.used --format=csv,noheader; else echo "!! no nvidia-smi: this is not a GPU node"; fi
echo "== time left on this allocation:"; squeue -u "$USER" -h -o "   job %i  limit %l  left %L" 2>/dev/null
if curl --noproxy '*' -s -m 3 http://127.0.0.1:11434/api/tags >/dev/null 2>&1; then
  echo "== Ollama already running"
else
  echo "== starting Ollama ..."
  nohup ollama serve > "$HOME/ollama_server_$(date +%Y%m%d_%H%M).log" 2>&1 &
  for i in 1 2 3 4 5 6 7 8 9 10; do sleep 2; curl --noproxy '*' -s -m 3 http://127.0.0.1:11434/api/tags >/dev/null 2>&1 && break; done
fi
ollama list 2>&1 | head -20
echo "== ready. Next:  bash run_organoid.sh check"
export PATH=/usr/local/apps/texlive/2024/bin/x86_64-linux:/usr/local/libpoppler/22.12.0/bin:$PATH   # TeX 2024 first
