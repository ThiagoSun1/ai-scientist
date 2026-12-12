#!/usr/bin/env bash
# One command, whole organoid pipeline. IDEA=N overrides the automatic idea pick.
REPO=/path/to/work/AI-Scientist-v2; DATA=/path/to/work/organoid_data
cd "$REPO" || exit 1
say(){ echo; echo "=== $(date '+%F %T')  $*"; }
die(){ echo "STOPPED: $*"; exit 1; }
source ./node_env.sh
left=$(squeue -h -u "$USER" -o "%L" 2>/dev/null | head -1)
say "time left on allocation: ${left:-unknown}  (the full run needs ~9-10 h)"

say "1/7 models"
ollama list | grep -q "^ais-coder" || die "ais-coder tag missing (run: python set_models.py --apply)"
ollama list | grep -q "^ais-general" || die "ais-general tag missing (run: bash switch_to_qwen4.sh)"
ollama list | grep -q "^ais-review" || die "ais-review tag missing (run: bash switch_to_qwen4.sh)"
echo "ais-coder (qwen3-coder-next) and ais-general (qwen3.8:27b) present"

say "2/7 anndata + scanpy"
python -c "import anndata, scanpy" 2>/dev/null || pip install anndata scanpy || die "pip install failed"
python -c "import anndata, scanpy; print('ok')" || die "anndata/scanpy not importable"

say "3/7 single-cell data present?"
python - <<'PY' || die "single-cell data is missing: run extract_heoca_liver.py --apply and extract_hlica_liver.py first"
import json, os, sys
m = json.load(open("/path/to/work/organoid_data/SC_MANIFEST.json"))["scrna"]
names = {e["name"] for e in m if os.path.exists(e["path"])}
need = {"heoca_all_organoids"}
print("found:", sorted(names))
sys.exit(0 if need <= names else 1)
PY

say "4/7 tell the agent and idea generator about the data"
python add_sc_mode.py . || die "add_sc_mode.py failed"
python add_data_to_atlas.py . && python data_facts.py --topic ai_scientist/ideas/organoid_atlas.md > /dev/null || die "atlas topic update failed"

say "5/7 checks"
bash run_organoid.sh check 2>&1 | tee /tmp/check_out.txt
grep -q "MISSING" /tmp/check_out.txt && die "a check is [MISSING]"

say "5b/7 preflight (tools, models, long prompt, vision)"
python preflight.py || die "preflight reported problems"

say "6/7 generate ideas and pick one"
bash run_organoid.sh ideate || die "idea generation failed"
if [ -z "${IDEA:-}" ]; then
IDEA=$(python - <<'PY'
import json, sys
ideas = json.load(open("ai_scientist/ideas/organoid_atlas.json"))
terms = ["held-out", "leave-one", "hold out", "null", "permut", "shuffl", "per-dataset", "per-donor", "cross-dataset", "calibrat", "baseline", "donor", "dataset"]
bad = ["drug", "clinical", "patient", "trajector", "pseudotime", "perturb", "spatial"]
scored = [(sum(json.dumps(d).lower().count(w) for w in terms) - 2 * sum(json.dumps(d).lower().count(w) for w in bad), i) for i, d in enumerate(ideas)]
for s, i in scored:
    print(f"idea {i}: score {s} | {ideas[i].get('Title')}", file=sys.stderr)
print(max(scored, key=lambda x: (x[0], -x[1]))[1])
PY
)
fi
echo "Chosen idea: $IDEA"
[ -n "$IDEA" ] || die "ideation produced no ideas; see the log above"
python -c "import json;d=json.load(open('ai_scientist/ideas/organoid_atlas.json'))[int('$IDEA')];print(d.get('Title'));print(d.get('Short Hypothesis'))"

say "7/7 launch the full run"
bash run_organoid.sh launch "$IDEA"
say "FINISHED"
