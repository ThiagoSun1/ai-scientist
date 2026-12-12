#!/usr/bin/env python3
"""Cut the liver/biliary organoid cells out of the full HEOCA atlas file (run with sc_venv python).
    python extract_heoca_liver.py            # plan only: shows what would be kept
    python extract_heoca_liver.py --apply    # writes sc/heoca_liver_organoid.h5ad and updates SC_MANIFEST.json
"""
import argparse, json, os, re, sys
import numpy as np, pandas as pd, anndata as ad
import scipy.sparse as sp
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from census_fetch import slim_genes, summarize_obs, SUMMARY_COLS

ap = argparse.ArgumentParser()
ap.add_argument("--src", default="/path/to/work/organoid_data/raw/40f7635e-7fcd-4ede-82e9-0d32753a6b82.h5ad")
ap.add_argument("--out", default="/path/to/work/organoid_data")
ap.add_argument("--max-cells", type=int, default=40000)
ap.add_argument("--per-pub-cap", type=int, default=6000)
ap.add_argument("--max-genes", type=int, default=8000)
ap.add_argument("--apply", action="store_true")
a = ap.parse_args()

full = ad.read_h5ad(a.src, backed="r")
obs = full.obs
pat = re.compile(r"liver|hepat|bile|biliary|cholang", re.I)
mask = np.zeros(full.n_obs, bool)
for c in ("tissue", "tissue_general"):
    if c in obs:
        mask |= obs[c].astype(str).str.contains(pat).to_numpy()
print(f"liver/biliary cells in atlas: {mask.sum():,} of {full.n_obs:,}")
sel = obs[mask]
print("tissue labels kept:", dict(sel["tissue"].astype(str).value_counts()))
pub = "publication" if "publication" in sel else "donor_id"
print(f"per {pub}:", dict(sel[pub].astype(str).value_counts().head(15)))
rng = np.random.RandomState(0)
keep = []
for _, g in pd.Series(np.where(mask)[0]).groupby(sel[pub].astype(str).to_numpy()):
    v = g.to_numpy()
    keep.append(rng.choice(v, min(len(v), a.per_pub_cap), replace=False))
keep = np.concatenate(keep)
if len(keep) > a.max_cells:
    keep = rng.choice(keep, a.max_cells, replace=False)
keep = np.sort(keep)
print(f"plan: keep {len(keep):,} cells (cap {a.per_pub_cap:,} per {pub}, {a.max_cells:,} total)")
print("matrix: raw present:", full.raw is not None, "| layers:", list(full.layers.keys()))
if not a.apply:
    print("\nPLAN ONLY. Re-run with --apply to write the file."); sys.exit()

print("reading selected cells ...")
sub = full[keep].to_memory()
if sub.raw is not None:
    X, var = sub.raw.X, sub.raw.var
    src_name = "raw.X"
else:
    X, var, src_name = sub.X, sub.var, "X"
chk = X.data[:20000] if sp.issparse(X) else np.asarray(X).ravel()[:20000]
is_int = bool(np.allclose(chk, np.round(chk)))
print(f"expression source: {src_name}; integer counts: {is_int}; max {chk.max():.2f}")
new = ad.AnnData(X=X.tocsr() if sp.issparse(X) else X, obs=sub.obs.copy(), var=var.copy())
if "dataset_id" not in new.obs and "publication" in new.obs:
    new.obs["dataset_id"] = new.obs["publication"].astype(str)
keepcols = [c for c in ("cell_type","level_1","level_2","tissue","tissue_type","disease","assay","donor_id","dataset_id",
            "publication","sex","development_stage","derive","protocol","time","batch","is_primary_data") if c in new.obs]
new.obs = new.obs[keepcols].copy()
if "feature_name" not in new.var:
    new.var["feature_name"] = new.var_names.astype(str)
slim, n_all = slim_genes(new, 0.005, a.max_genes)
os.makedirs(os.path.join(a.out, "sc"), exist_ok=True)
path = os.path.abspath(os.path.join(a.out, "sc", "heoca_liver_organoid.h5ad"))
slim.write_h5ad(path, compression="gzip")
print(f"wrote {path}: {slim.n_obs:,} cells x {slim.n_vars:,} genes (of {n_all:,}); counts={is_int}")
cols = SUMMARY_COLS + ("publication", "level_1", "level_2", "derive", "protocol")
entry = {"name": "heoca_liver_organoid", "kind": "scrna",
         "title": "HEOCA v1.0 human liver/biliary organoid cells" + ("" if is_int else " (X holds normalized values, NOT raw counts)"),
         "path": path, "n_cells": int(slim.n_obs), "n_genes": int(slim.n_vars),
         "selection": "HEOCA full atlas, tissue matches liver/biliary, spread over publications",
         "census_version": "HEOCA v1.0 direct h5ad", "x_is_raw_counts": is_int,
         "obs_columns": summarize_obs(slim.obs, cols)}
mp = os.path.join(a.out, "SC_MANIFEST.json")
old = json.load(open(mp)).get("scrna", []) if os.path.exists(mp) else []
merged = [e for e in old if e["name"] != entry["name"] and os.path.exists(e.get("path", ""))] + [entry]
json.dump({"scrna": merged}, open(mp, "w"), indent=2)
print("SC_MANIFEST.json now lists:", ", ".join(e["name"] for e in merged))
