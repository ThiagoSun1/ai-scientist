#!/usr/bin/env python3
"""Memory-lean extraction of the WHOLE HEOCA atlas (all cells, no sampling) into sc/heoca_all_organoids.h5ad and
SC_MANIFEST.json. The general extraction script loaded the processed matrix, the raw matrix and copies at the same time
(over 120 GB, killed by the job's memory limit). This one reads only the raw counts and the annotations.
    python extract_full_lean.py [--src <atlas.h5ad>] [--min-cells 50]
Keeps every gene detected in at least --min-cells cells (default 50, so small organoid types such as thyroid keep their
own genes), raw integer counts in X (float32, CSR), readable gene names, and the useful annotation columns.
"""
import argparse, json, os, sys, time
import numpy as np, pandas as pd, scipy.sparse as sp, h5py, anndata as ad
try:
    from anndata.io import read_elem
except ImportError:
    from anndata.experimental import read_elem
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from census_fetch import summarize_obs, SUMMARY_COLS

ap = argparse.ArgumentParser()
ap.add_argument("--src", default="/path/to/output/organoid_data/raw/40f7635e-7fcd-4ede-82e9-0d32753a6b82.h5ad")
ap.add_argument("--out", default="/path/to/output/organoid_data")
ap.add_argument("--name", default="heoca_all_organoids")
ap.add_argument("--min-cells", type=int, default=50)
a = ap.parse_args()
t0 = time.time()
gb = lambda m: (m.data.nbytes + m.indices.nbytes + m.indptr.nbytes) / 1e9
lim = os.environ.get("SLURM_MEM_PER_NODE")
print(f"job memory limit (SLURM_MEM_PER_NODE): {lim + ' MB' if lim else 'not set'}", flush=True)

with h5py.File(a.src, "r") as h:
    if "raw" not in h or "X" not in h["raw"]:
        sys.exit("STOPPED: no raw/X in the file; nothing written")
    print("reading annotations ...", flush=True)
    obs = read_elem(h["obs"])
    var = read_elem(h["raw/var"]) if "var" in h["raw"] else read_elem(h["var"])
    print(f"reading raw counts ({len(obs):,} cells) ...", flush=True)
    X = read_elem(h["raw/X"])
if not sp.issparse(X):
    sys.exit("STOPPED: raw/X is dense; this script expects a sparse matrix. Nothing written.")
X = sp.csr_matrix(X)
print(f"raw counts: {X.shape[0]:,} x {X.shape[1]:,}, {X.nnz:,} non-zeros, {gb(X):.1f} GB in memory ({time.time()-t0:.0f} s)", flush=True)

chk = X.data[:200000]
if not np.allclose(chk, np.round(chk)):
    sys.exit("STOPPED: raw/X is not integer counts; nothing written")
if X.data.dtype != np.float32:
    X.data = X.data.astype(np.float32)
print(f"integer counts: yes; max {X.data.max():.0f}; fraction of zeros {1 - X.nnz / (X.shape[0] * X.shape[1]):.3f}", flush=True)

ncells = np.bincount(X.indices, minlength=X.shape[1])
keep = np.where(ncells >= a.min_cells)[0]
X = X[:, keep]
var = var.iloc[keep].copy()
names = var["feature_name"].astype(str) if "feature_name" in var else pd.Series(var.index.astype(str), index=var.index)
var["gene_id"] = var.index.astype(str)
var.index = pd.Index(ad.utils.make_index_unique(pd.Index(names.values)))
var["feature_name"] = var.index
print(f"genes kept (detected in >= {a.min_cells} cells): {len(keep):,} of {len(ncells):,}", flush=True)

cols = [c for c in ("cell_type", "level_1", "level_2", "tissue", "detail_tissue", "tissue_type", "disease", "assay", "donor_id",
                    "publication", "sample_id", "batch", "sex", "development_stage", "suspension_type", "protocol", "derive",
                    "time", "is_primary_data") if c in obs.columns]
obs = obs[cols].copy()
obs["dataset_id"] = obs["publication"].astype(str) if "publication" in obs else "heoca"
obs.index = obs.index.astype(str)

adata = ad.AnnData(X=X, obs=obs, var=var)
os.makedirs(os.path.join(a.out, "sc"), exist_ok=True)
path = os.path.abspath(os.path.join(a.out, "sc", f"{a.name}.h5ad"))
print(f"writing {path} (lzf) ...", flush=True)
adata.write_h5ad(path, compression="lzf")
print(f"wrote {path}: {adata.n_obs:,} cells x {adata.n_vars:,} genes; counts=True; {os.path.getsize(path)/1e9:.1f} GB on disk "
      f"({time.time()-t0:.0f} s)", flush=True)

entry = {"name": a.name, "kind": "scrna", "path": path, "n_cells": int(adata.n_obs), "n_genes": int(adata.n_vars),
         "title": "HEOCA, all organoid cells from 21 organoid types (no sampling: all counts and proportions are real), "
                  f"genes detected in >= {a.min_cells} cells",
         "selection": f"all cells of {os.path.basename(a.src)}", "census_version": "provided file", "x_is_raw_counts": True,
         "obs_columns": summarize_obs(adata.obs, SUMMARY_COLS + ("publication", "level_1", "level_2", "derive", "protocol", "time"))}
mp = os.path.join(a.out, "SC_MANIFEST.json")
old = json.load(open(mp)).get("scrna", []) if os.path.exists(mp) else []
merged = [e for e in old if e["name"] != a.name and os.path.exists(e.get("path", ""))] + [entry]
json.dump({"scrna": merged}, open(mp, "w"), indent=2)
print("SC_MANIFEST.json now lists:", ", ".join(e["name"] for e in merged))
