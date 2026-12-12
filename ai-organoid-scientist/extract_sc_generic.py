#!/usr/bin/env python3
"""Sample a single-cell .h5ad down to a workable size and ADD it to SC_MANIFEST.json (existing entries are left untouched).
Same recipe as the earlier extraction scripts: raw integer counts, the best-detected genes (named by symbol), cells spread over studies and cell types.
    python extract_sc_generic.py --src <file.h5ad> --name <short_name> --title "<description>" [--group-cols publication,level_2] [--dataset-id-col publication]
Output: <out>/sc/<name>.h5ad and a new entry in <out>/SC_MANIFEST.json.   Run with the pipeline's python (agent_venv).
"""
import argparse, json, os, sys
import numpy as np, pandas as pd, anndata as ad
import scipy.sparse as sp
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from census_fetch import slim_genes, summarize_obs, SUMMARY_COLS

ap = argparse.ArgumentParser()
ap.add_argument("--src", required=True); ap.add_argument("--name", required=True); ap.add_argument("--title", required=True)
ap.add_argument("--out", default="/path/to/output/organoid_data")
ap.add_argument("--group-cols", default="", help="comma list; cells are capped per combination (default: study column + cell_type)")
ap.add_argument("--dataset-id-col", default="", help="column to copy into 'dataset_id' if that column is missing (e.g. publication)")
ap.add_argument("--group-cap", type=int, default=3000); ap.add_argument("--max-cells", type=int, default=40000); ap.add_argument("--max-genes", type=int, default=8000)
a = ap.parse_args()

full = ad.read_h5ad(a.src, backed="r"); obs = full.obs
print(f"{a.src}: {full.n_obs:,} cells x {full.n_vars:,} genes; raw present: {full.raw is not None}")
study = next((c for c in ([a.dataset_id_col] if a.dataset_id_col else []) + ["dataset_id", "publication", "STUDY", "donor_id"] if c in obs), None)
cols = [c for c in (a.group_cols.split(",") if a.group_cols else [study, "cell_type"]) if c and c in obs]
print("sampling groups:", cols or "(none: uniform)")
rng = np.random.RandomState(0)
key = obs[cols].astype(str).agg("|".join, axis=1).to_numpy() if cols else np.array(["all"] * full.n_obs)
groups = pd.Series(np.arange(full.n_obs)).groupby(key).apply(lambda s: s.to_numpy())
cap = a.group_cap
while True:
    keep = np.concatenate([rng.choice(v, min(len(v), cap), replace=False) for v in groups])
    if len(keep) <= a.max_cells or cap < 10: break
    cap = int(cap * 0.9); rng = np.random.RandomState(0)
keep = np.sort(keep)
print(f"keeping {len(keep):,} cells from {len(groups)} groups (cap {cap} per group)")
sub = full[keep].to_memory()
if sub.raw is not None: X, var, src_name = sub.raw.X, sub.raw.var, "raw.X"
else: X, var, src_name = sub.X, sub.var, "X"
chk = X.data[:20000] if sp.issparse(X) else np.asarray(X).ravel()[:20000]
is_int = bool(np.allclose(chk, np.round(chk)))
print(f"expression source: {src_name}; integer counts: {is_int}; max {chk.max():.1f}")
if not is_int: sys.exit("STOPPED: the expression values are not integer counts, so this file cannot be used as raw counts. Nothing was written.")
new = ad.AnnData(X=X.tocsr() if sp.issparse(X) else X, obs=sub.obs.copy(), var=var.copy())
if "dataset_id" not in new.obs and study: new.obs["dataset_id"] = new.obs[study].astype(str)
keepcols = [c for c in ("cell_type", "level_1", "level_2", "author_cell_type", "tissue", "tissue_general", "tissue_type", "disease", "assay", "donor_id", "dataset_id", "publication",
            "sex", "development_stage", "suspension_type", "protocol", "derive", "time", "detail_tissue", "is_primary_data") if c in new.obs]
new.obs = new.obs[keepcols].copy()
if "feature_name" not in new.var: new.var["feature_name"] = new.var_names.astype(str)
slim, n_all = slim_genes(new, 0.005, a.max_genes)
os.makedirs(os.path.join(a.out, "sc"), exist_ok=True)
path = os.path.abspath(os.path.join(a.out, "sc", f"{a.name}.h5ad")); slim.write_h5ad(path, compression="gzip")
print(f"wrote {path}: {slim.n_obs:,} cells x {slim.n_vars:,} genes (of {n_all:,}); counts=True")
entry = {"name": a.name, "kind": "scrna", "title": a.title, "path": path, "n_cells": int(slim.n_obs), "n_genes": int(slim.n_vars), "selection": f"sampled from {os.path.basename(a.src)}",
         "census_version": "provided file", "x_is_raw_counts": True, "obs_columns": summarize_obs(slim.obs, SUMMARY_COLS + ("publication", "level_1", "level_2", "author_cell_type", "derive", "protocol"))}
mp = os.path.join(a.out, "SC_MANIFEST.json")
old = json.load(open(mp)).get("scrna", []) if os.path.exists(mp) else []
merged = [e for e in old if e["name"] != entry["name"] and os.path.exists(e.get("path", ""))] + [entry]
json.dump({"scrna": merged}, open(mp, "w"), indent=2)
print("SC_MANIFEST.json now lists:", ", ".join(e["name"] for e in merged))
