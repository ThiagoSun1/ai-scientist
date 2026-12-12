#!/usr/bin/env python3
"""Cut a balanced sample out of the HLiCA healthy-human-liver atlas file (run with sc_venv python).
    python extract_hlica_liver.py            # writes sc/hlica_liver_primary.h5ad and adds it to SC_MANIFEST.json
"""
import argparse, json, os, sys
import numpy as np, pandas as pd, anndata as ad
import scipy.sparse as sp
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from census_fetch import slim_genes, summarize_obs, SUMMARY_COLS

ap = argparse.ArgumentParser()
ap.add_argument("--src", default="/path/to/work/organoid_data/raw/537e75ec-90e5-479d-84e9-d3f8793a3414.h5ad")
ap.add_argument("--out", default="/path/to/work/organoid_data")
ap.add_argument("--max-cells", type=int, default=40000)
ap.add_argument("--per-study-cap", type=int, default=5000)
ap.add_argument("--max-genes", type=int, default=8000)
a = ap.parse_args()

full = ad.read_h5ad(a.src, backed="r")
obs = full.obs
grp = "STUDY" if "STUDY" in obs else "donor_id"
print(f"atlas: {full.n_obs:,} cells; grouping by {grp}")
print(f"per {grp}:", dict(obs[grp].astype(str).value_counts()))
rng = np.random.RandomState(0)
keep = []
for _, g in pd.Series(np.arange(full.n_obs)).groupby(obs[grp].astype(str).to_numpy()):
    v = g.to_numpy()
    keep.append(rng.choice(v, min(len(v), a.per_study_cap), replace=False))
keep = np.concatenate(keep)
if len(keep) > a.max_cells:
    keep = rng.choice(keep, a.max_cells, replace=False)
keep = np.sort(keep)
print(f"keeping {len(keep):,} cells (cap {a.per_study_cap:,} per {grp}, {a.max_cells:,} total)")
sub = full[keep].to_memory()
if sub.raw is not None:
    X, var, src_name = sub.raw.X, sub.raw.var, "raw.X"
else:
    X, var, src_name = sub.X, sub.var, "X"
chk = X.data[:20000] if sp.issparse(X) else np.asarray(X).ravel()[:20000]
is_int = bool(np.allclose(chk, np.round(chk)))
print(f"expression source: {src_name}; integer counts: {is_int}; max {chk.max():.2f}")
new = ad.AnnData(X=X.tocsr() if sp.issparse(X) else X, obs=sub.obs.copy(), var=var.copy())
new.obs["dataset_id"] = new.obs[grp].astype(str)
keepcols = [c for c in ("cell_type", "author_cell_type", "tissue", "tissue_type", "disease", "assay", "donor_id", "dataset_id",
            "research_centre", "sex", "development_stage", "donor_age", "suspension_type", "sample_preservation_method",
            "condition", "is_primary_data") if c in new.obs]
new.obs = new.obs[keepcols].copy()
if "feature_name" not in new.var:
    new.var["feature_name"] = new.var_names.astype(str)
slim, n_all = slim_genes(new, 0.005, a.max_genes)
os.makedirs(os.path.join(a.out, "sc"), exist_ok=True)
path = os.path.abspath(os.path.join(a.out, "sc", "hlica_liver_primary.h5ad"))
slim.write_h5ad(path, compression="gzip")
print(f"wrote {path}: {slim.n_obs:,} cells x {slim.n_vars:,} genes (of {n_all:,}); counts={is_int}")
cols = SUMMARY_COLS + ("research_centre", "author_cell_type", "suspension_type", "donor_age")
entry = {"name": "hlica_liver_primary", "kind": "scrna",
         "title": "HLiCA v1.0 healthy human liver tissue cells (primary tissue, scRNA and snRNA)" + ("" if is_int else " (X NOT raw counts)"),
         "path": path, "n_cells": int(slim.n_obs), "n_genes": int(slim.n_vars),
         "selection": "HLiCA all-cells atlas, spread evenly over contributing studies",
         "census_version": "HLiCA v1.0 direct h5ad", "x_is_raw_counts": is_int,
         "obs_columns": summarize_obs(slim.obs, cols)}
mp = os.path.join(a.out, "SC_MANIFEST.json")
old = json.load(open(mp)).get("scrna", []) if os.path.exists(mp) else []
merged = [e for e in old if e["name"] != entry["name"] and os.path.exists(e.get("path", ""))] + [entry]
json.dump({"scrna": merged}, open(mp, "w"), indent=2)
print("SC_MANIFEST.json now lists:", ", ".join(e["name"] for e in merged))
