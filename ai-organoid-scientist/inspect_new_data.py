#!/usr/bin/env python3
"""Read-only look inside the two new single-cell files (nothing is written or changed)."""
import os, sys
import numpy as np, scipy.sparse as sp, anndata as ad
FILES = {"TISSUE": "/path/to/project/OMICS/census_liver_tissue_liver_cell_only_357k.h5ad", "ORGANOID": "/path/to/output/liver/subset_liver_bileduct_gallbladder.h5ad"}
KEYS = ["tissue", "tissue_general", "tissue_type", "cell_type", "disease", "assay", "donor_id", "dataset_id", "suspension_type", "development_stage", "sex", "is_primary_data", "publication", "level_1", "level_2", "author_cell_type", "study", "STUDY", "batch"]
for name, p in FILES.items():
    print("\n" + "=" * 100 + f"\n{name}: {p}")
    if not os.path.exists(p): print("  NOT FOUND"); continue
    print(f"  file size: {os.path.getsize(p) / 1e9:.2f} GB")
    a = ad.read_h5ad(p, backed="r")
    print(f"  shape: {a.n_obs:,} cells x {a.n_vars:,} genes | raw present: {a.raw is not None} | layers: {list(a.layers.keys())} | obsm: {list(a.obsm.keys())[:6]}")
    print("  obs columns:", list(a.obs.columns))
    print("  var columns:", list(a.var.columns)[:12], "| gene names look like:", list(a.var_names[:5]), "| Ensembl-style names:", int(sum(str(x).startswith("ENSG") for x in a.var_names[:2000])), "of the first 2000")
    for k in KEYS:
        if k in a.obs:
            vc = a.obs[k].astype(str).value_counts()
            print(f"  {k} ({len(vc)} values): " + ", ".join(f"{v} ({c:,})" for v, c in vc.head(8).items()))
    try:
        sub = a.X[:300]; sub = sub.toarray() if sp.issparse(sub) else np.asarray(sub)
        nz = sub[sub != 0]; print(f"  X (first 300 cells): integer counts = {bool(np.allclose(nz, np.round(nz)))}, max = {nz.max():.1f}, min nonzero = {nz.min():.3f}")
    except Exception as e: print("  could not read X:", e)
    if a.raw is not None:
        try:
            r = a.raw.X[:300]; r = r.toarray() if sp.issparse(r) else np.asarray(r); nz = r[r != 0]
            print(f"  raw.X (first 300 cells): integer counts = {bool(np.allclose(nz, np.round(nz)))}, max = {nz.max():.1f}")
        except Exception as e: print("  could not read raw.X:", e)
