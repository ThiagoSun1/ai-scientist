#!/usr/bin/env python3
"""Tell the AI Scientist's experiment agent about the REAL liver organoid data (GEO mode).

    python add_geo_mode.py /path/to/work/AI-Scientist-v2

Patches treesearch/agent_manager.py (backup: agent_manager.py.before_geomode). Active only when the
environment variable ORGANOID_DATA_DIR points to a folder containing MANIFEST.json. Idempotent.
"""
import pathlib, shutil, sys

root = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
p = root / "ai_scientist" / "treesearch" / "agent_manager.py"
t = p.read_text()
if "_GEO_GOALS_PATCH" in t:
    sys.exit("[skip] already applied")

METHOD = '''    def _apply_geo_goals(self, geo_dir, manifest_path):
        """_GEO_GOALS_PATCH: real-data stage goals built from MANIFEST.json."""
        import json as _json

        m = _json.load(open(manifest_path))
        lines = []
        for d in m["datasets"]:
            cols = "; ".join(
                f"{c} ({v['n_unique']} distinct, e.g. {', '.join(str(x) for x in v['examples'][:4])})"
                for c, v in list(d["metadata_columns"].items())[:10]
            )
            scale = "log-scaled expression" if d.get("looks_log_scaled") else (
                "integer counts" if d.get("integer_valued") else "linear-scale expression")
            lines.append(
                f"* {d['accession']} - {d['title'][:90]}: {d['n_samples']} samples x {d['n_features']} features ({scale}). "
                f"Files: {d['dir']}/expression.csv.gz (rows = samples, columns = features, first column = sample_id) "
                f"and {d['dir']}/metadata.csv (first column = sample_id). Metadata columns: {cols}."
            )
        data_text = (
            "REAL DATA (already downloaded, read these local files with pandas; do NOT download anything, "
            "do NOT use HuggingFace, do NOT create synthetic data):\\n" + "\\n".join(lines) +
            "\\nLabels and groups must be derived from the metadata columns above. Datasets are small, so use "
            "cross-validation or leave-one-dataset-out splits and report the spread over repeated splits or seeds, "
            "not a single number."
        )
        honesty = (
            "HONESTY RULES: every number, table and plot must be computed by code that ran in this experiment and be "
            "printed or saved from it. Never type results by hand or hard-code metric values. Any baseline that is "
            "reported (for example logistic regression, random forest, XGBoost-style gradient boosting from scikit-learn) "
            "must actually be trained and evaluated on the same splits. If something could not be run, say so instead "
            "of inventing it."
        )
        text = {
            1: "- Load the SMALLEST dataset listed below and get a basic working pipeline: split, fit a regularized baseline, "
               "report held-out metrics.\\n- " + data_text + "\\n- " + honesty,
            2: "- Tune hyperparameters of the same model family from the previous stage (do not change the model family).\\n"
               "- Extend the experiment to ALL datasets listed below and report per-dataset results.\\n- " + data_text + "\\n- " + honesty,
            3: "- Explore a novel, well-motivated improvement related to the research idea and compare it against the baselines "
               "on ALL datasets, including cross-dataset or leave-one-dataset-out evaluation where the labels are compatible.\\n- "
               + data_text + "\\n- " + honesty,
            4: "- Run systematic ablations of the components of the method on the same datasets as the previous stage.\\n- "
               + data_text + "\\n- " + honesty,
        }
        for k, v in text.items():
            self.main_stage_goals[k] = v.replace("{", "(").replace("}", ")")
        print(f"[green]GEO mode: stage goals use {len(lines)} real dataset(s) from {geo_dir}[/green]")

'''

anchor_method = "    def _get_max_iterations(self, stage_number: int) -> int:"
anchor_init = "        # Create initial stage\n        self._create_initial_stage()\n"
call = (
    "        # _GEO_GOALS_PATCH: switch to real-data goals when ORGANOID_DATA_DIR/MANIFEST.json exists\n"
    "        import os as _os\n"
    '        _geo_dir = _os.environ.get("ORGANOID_DATA_DIR", "")\n'
    '        _manifest = _os.path.join(_geo_dir, "MANIFEST.json") if _geo_dir else ""\n'
    "        if _manifest and _os.path.exists(_manifest):\n"
    "            self._apply_geo_goals(_geo_dir, _manifest)\n"
)
for a in (anchor_method, anchor_init):
    if t.count(a) != 1:
        sys.exit(f"[FAIL] anchor found {t.count(a)}x (expected 1): {a[:50]!r}; nothing changed")
t = t.replace(anchor_method, METHOD + anchor_method).replace(anchor_init, call + anchor_init)
try:
    compile(t, str(p), "exec")
except SyntaxError as e:
    sys.exit(f"[FAIL] would not compile ({e}); nothing changed")
shutil.copy2(p, p.with_name(p.name + ".before_geomode"))
p.write_text(t)
print("[ok] agent_manager.py: GEO mode added (active when ORGANOID_DATA_DIR/MANIFEST.json exists)")
