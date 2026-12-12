#!/usr/bin/env bash
# Create the three model tags the pipeline uses (Ollama must be running).
#   ais-coder, ais-general -> qwen4:35b-a3b   (code, ideas, judging, writing)
#   ais-review             -> qwen3.8:27b     (science review, paper review)
set -e
ollama pull qwen4:35b-a3b
ollama pull qwen3.8:27b
printf 'FROM qwen4:35b-a3b\nPARAMETER num_ctx 131072\n' > /tmp/mf.q4
printf 'FROM qwen3.8:27b\nPARAMETER num_ctx 131072\n' > /tmp/mf.q38
ollama create ais-coder -f /tmp/mf.q4
ollama create ais-general -f /tmp/mf.q4
ollama create ais-review -f /tmp/mf.q38
for t in ais-coder ais-general ais-review; do ollama cp "$t" "ollama/$t"; done
ollama list | grep -E "NAME|ais-"
