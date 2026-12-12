#!/usr/bin/env python3
"""Tell the AI Scientist about the PRIMARY single-cell data (SC mode).

    python add_sc_mode.py /path/to/work/AI-Scientist-v2          (run add_geo_mode.py first if you want bulk data as secondary)

1. agent_manager.py: when ORGANOID_DATA_DIR/SC_MANIFEST.json exists, every stage's goals start with the single-cell
   datasets (file, size, obs columns) as PRIMARY data, explain the donor/dataset-level splitting rule, and explain the only
   allowed way to get more data (census_fetch.py through sc_venv). Existing bulk-GEO goals become SECONDARY data.
2. run_organoid.sh: adds checks for anndata/scanpy and for SC_MANIFEST.json (needed to launch).
Idempotent. Backups: <file>.before_sc
"""
import pathlib, re, shutil, sys

root = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
am = root / "ai_scientist" / "treesearch" / "agent_manager.py"
rs = root / "run_organoid.sh"
t = am.read_text()
if "_SC_GOALS_PATCH" in t:
    print("[skip] agent_manager.py: already applied")
else:
    METHOD = '''    def _apply_sc_goals(self, sc_dir, manifest_path):
        """_SC_GOALS_PATCH: single-cell datasets are the PRIMARY data in every stage goal."""
        import json as _json

        m = _json.load(open(manifest_path))
        lines = []
        for d in m["scrna"]:
            cols = "; ".join(
                f"{c} ({v['n_unique']} values, e.g. {', '.join(v['top'][:4])})"
                for c, v in list(d["obs_columns"].items())[:8]
            )
            lines.append(
                f"* {d['name']} - {d['title']}: {d['n_cells']} cells x {d['n_genes']} genes. File: {d['path']} "
                f"(AnnData .h5ad; X = raw counts, var_names = gene symbols; obs columns: {cols})."
            )
        primary = (
            "PRIMARY DATA - use these FIRST (single-cell RNA-seq, already downloaded; read with "
            "import anndata; adata = anndata.read_h5ad(path)):\\n" + "\\n".join(lines) +
            "\\nCells from one donor or dataset are not independent: evaluate generalization by holding out whole donors or "
            "whole datasets, never random cells. Normalize (library size, log1p) inside your code and print how many cells "
            "and genes you really use; if you subsample, say so."
        )
        more = (
            "MORE DATA (only if the primary data cannot answer the question): fetch extra human cells from CELLxGENE Census "
            "with the helper  /path/to/work/sc_venv/bin/python /path/to/work/AI-Scientist-v2/census_fetch.py --describe --filter "
            "\\"<obs filter>\\"  (look first) and then  ... --filter \\"<obs filter>\\" --max-cells 20000 --out <file.h5ad> . "
            "Use ONLY the data listed here or obtained through this helper; never invent datasets, accession numbers or numbers. "
            "Run the helper with subprocess and print the PROVENANCE line it prints."
        )
        stage_text = {
            1: "- Load the smallest primary dataset and build a basic working pipeline with held-out donors or datasets.",
            2: "- Tune hyperparameters of the same method, then extend it to ALL primary datasets and report each one.",
            3: "- Explore a novel, well-motivated improvement related to the research idea and compare it with baselines on "
               "all primary data, including cross-dataset evaluation (for example train on organoid cells, test on primary tissue).",
            4: "- Run systematic ablations of the method on the same data as the previous stage.",
        }
        honesty = (
            "HONESTY RULES: every number, table and plot must be computed by code that ran in this experiment. Never type results "
            "by hand or hard-code metric values. Any baseline that is reported must actually be trained and evaluated on the same "
            "splits. If something could not be run, say so instead of inventing it."
        )
        for k in (1, 2, 3, 4):
            base = self.main_stage_goals.get(k, "")
            if "HONESTY RULES" in base:  # bulk GEO goals are installed: keep them, but as SECONDARY data
                base = base.replace("REAL DATA (already downloaded, read these local files with pandas; do NOT download anything, ",
                                    "SECONDARY DATA - bulk expression tables, use after the primary data (already downloaded, read these local files with pandas; do NOT download anything yourself, ")
                text = primary + "\\n" + more + "\\n" + base
            else:
                text = stage_text[k] + "\\n- " + primary + "\\n- " + more + "\\n- " + honesty
            self.main_stage_goals[k] = text.replace("{", "(").replace("}", ")")
        print(f"[green]SC mode: {len(lines)} primary single-cell dataset(s) from {sc_dir}[/green]")

'''
    a1 = "    def _get_max_iterations(self, stage_number: int) -> int:"
    a2 = "            self._apply_geo_goals(_geo_dir, _manifest)\n"
    if "_GEO_GOALS_PATCH" not in t:
        print("[note] add_geo_mode.py has not been applied; adding SC mode only (bulk GEO data will not be mentioned).")
        a2 = "        # Create initial stage\n        self._create_initial_stage()\n"
        call = ("        import os as _os\n"
                '        _geo_dir = _os.environ.get("ORGANOID_DATA_DIR", "")\n'
                '        _sc = _os.path.join(_geo_dir, "SC_MANIFEST.json") if _geo_dir else ""\n'
                "        if _sc and _os.path.exists(_sc):\n"
                "            self._apply_sc_goals(_geo_dir, _sc)\n")
        rep2 = call + a2
    else:
        # the SC block sits OUTSIDE the bulk 'if' (8 spaces) so it also runs when there is no bulk MANIFEST.json
        rep2 = (a2 + '        _sc = _os.path.join(_geo_dir, "SC_MANIFEST.json") if _geo_dir else ""\n'
                "        if _sc and _os.path.exists(_sc):\n"
                "            self._apply_sc_goals(_geo_dir, _sc)\n")
    for a in (a1, a2):
        if t.count(a) != 1:
            sys.exit(f"[FAIL] agent_manager.py anchor found {t.count(a)}x (expected 1): {a[:50]!r}; nothing changed")
    t = t.replace(a1, METHOD + a1).replace(a2, rep2)
    try:
        compile(t, str(am), "exec")
    except SyntaxError as e:
        sys.exit(f"[FAIL] agent_manager.py would not compile ({e}); nothing changed")
    shutil.copy2(am, am.with_name(am.name + ".before_sc"))
    am.write_text(t)
    print("[ok]   agent_manager.py: single-cell goals added")

if rs.exists():
    r = rs.read_text()
    if "SC_MANIFEST" in r:
        print("[skip] run_organoid.sh: already has the single-cell checks")
    else:
        m = re.search(r'^need "topic file.*$', r, re.M)
        if not m:
            print("[warn] run_organoid.sh: anchor not found; add the checks by hand")
        else:
            add = ('\nneed "anndata + scanpy in this environment (pip install anndata scanpy)" "python -c \'import anndata, scanpy\'"'
                   '\n[ "$1" = "launch" ] && need "single-cell data prepared: $DATA/SC_MANIFEST.json (run prep_sc_data.py --fetch in sc_venv)" "test -f $DATA/SC_MANIFEST.json"')
            r = r[: m.end()] + add + r[m.end():]
            shutil.copy2(rs, rs.with_name(rs.name + ".before_sc"))
            rs.write_text(r)
            print("[ok]   run_organoid.sh: checks added")
else:
    print("[skip] run_organoid.sh not found")
