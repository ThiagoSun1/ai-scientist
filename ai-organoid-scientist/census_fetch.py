#!/usr/bin/env python3
"""Query and fetch single-cell data from CELLxGENE Census.  Run it with the sc_venv python:

    /path/to/work/sc_venv/bin/python census_fetch.py --describe --filter "tissue_general == 'liver' and is_primary_data == True"
    /path/to/work/sc_venv/bin/python census_fetch.py --filter "cell_type == 'hepatocyte' and tissue_general == 'liver'" --max-cells 20000 --out /tmp/hep.h5ad

--describe  only reads cell metadata and prints counts (no expression download).
Without --describe it downloads up to --max-cells cells (spread over datasets), keeps the --max-genes best-detected genes,
and writes an AnnData .h5ad (X = raw counts, var_names = gene symbols, var['feature_id'] = Ensembl id).
Useful obs columns: tissue_general, tissue, cell_type, disease, assay, donor_id, dataset_id, tissue_type,
development_stage, sex, is_primary_data.
A PROVENANCE line is printed (filter, Census version, counts) so every result can be traced.
"""
import argparse, json, os, sys, urllib.parse

import numpy as np
import pandas as pd

OBS_COLS = ["soma_joinid", "dataset_id", "cell_type", "disease", "assay", "tissue", "tissue_general",
            "donor_id", "tissue_type", "development_stage", "sex", "is_primary_data"]
SUMMARY_COLS = ("cell_type", "disease", "assay", "tissue", "tissue_type", "development_stage", "dataset_id", "donor_id")


def open_census(version="latest"):
    import cellxgene_census
    try:
        return cellxgene_census.open_soma(census_version=version)
    except Exception as e:
        first = e
        print(f"  direct open failed: {type(e).__name__}: {str(e)[:160]}", file=sys.stderr)
    proxy = os.environ.get("https_proxy") or os.environ.get("HTTPS_PROXY") or os.environ.get("http_proxy") or os.environ.get("HTTP_PROXY")
    if not proxy:
        raise first
    import tiledbsoma
    u = urllib.parse.urlparse(proxy if "//" in proxy else "http://" + proxy)
    cfg = {"vfs.s3.proxy_host": u.hostname, "vfs.s3.proxy_port": str(u.port or 3128), "vfs.s3.proxy_scheme": u.scheme or "http"}
    print(f"  retrying with proxy {u.hostname}:{u.port} for the S3 data", file=sys.stderr)
    return cellxgene_census.open_soma(census_version=version, context=tiledbsoma.SOMATileDBContext(tiledb_config=cfg))


def read_obs(census, value_filter, columns=None):
    human = census["census_data"]["homo_sapiens"]
    avail = list(human.obs.schema.names)
    cols = [c for c in (columns or OBS_COLS) if c in avail]
    if "soma_joinid" not in cols:
        cols = ["soma_joinid"] + cols
    kw = {"column_names": cols}
    if value_filter:
        kw["value_filter"] = value_filter
    return human.obs.read(**kw).concat().to_pandas()


def stratified_sample(obs, max_cells, per_dataset_cap, seed=0):
    """At most per_dataset_cap cells from each dataset, then at most max_cells overall (uniform)."""
    if "dataset_id" not in obs:
        s = obs
    else:
        s = pd.concat([g.sample(n=min(len(g), per_dataset_cap), random_state=seed) for _, g in obs.groupby("dataset_id")])
    if len(s) > max_cells:
        s = s.sample(n=max_cells, random_state=seed)
    return s.sort_values("soma_joinid")


def fetch_adata(census, ids, obs_columns):
    import cellxgene_census
    return cellxgene_census.get_anndata(
        census, organism="Homo sapiens", obs_coords=[int(i) for i in ids],
        column_names={"obs": obs_columns, "var": ["feature_id", "feature_name"]})


def detect_fraction(X):
    n = X.shape[0]
    if hasattr(X, "getnnz"):
        return np.asarray(X.getnnz(axis=0)).ravel() / n
    return (np.asarray(X) > 0).sum(axis=0) / n


def slim_genes(adata, min_detect=0.005, max_genes=8000):
    """Keep the best-detected genes and give them unique symbol names."""
    frac = detect_fraction(adata.X)
    order = np.argsort(-frac)
    keep = np.sort(np.array([i for i in order[:max_genes] if frac[i] >= min_detect], dtype=int))
    out = adata[:, keep].copy()
    names = out.var["feature_name"].astype(str).tolist() if "feature_name" in out.var else [str(x) for x in out.var_names]
    seen, uniq = {}, []
    for n in names:
        k = seen.get(n, 0)
        seen[n] = k + 1
        uniq.append(n if k == 0 else f"{n}-{k}")
    out.var_names = uniq
    return out, int(len(frac))


def summarize_obs(obs, cols=SUMMARY_COLS):
    out = {}
    for c in cols:
        if c in obs:
            vc = obs[c].astype(str).value_counts()
            out[c] = {"n_unique": int(len(vc)), "top": [f"{k} ({v})" for k, v in vc.head(8).items()]}
    return out


def print_summary(obs, indent="   "):
    print(f"{indent}{len(obs):,} cells | " + " | ".join(f"{c}: {obs[c].nunique()}" for c in ("dataset_id", "donor_id", "cell_type") if c in obs))
    for c, v in summarize_obs(obs).items():
        print(f"{indent}{c} ({v['n_unique']}): " + ", ".join(v["top"][:6]))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--filter", required=True, help="Census obs value filter")
    ap.add_argument("--describe", action="store_true")
    ap.add_argument("--out", help="output .h5ad (required unless --describe)")
    ap.add_argument("--version", default="latest")
    ap.add_argument("--max-cells", type=int, default=20000)
    ap.add_argument("--per-dataset-cap", type=int, default=6000)
    ap.add_argument("--max-genes", type=int, default=8000)
    ap.add_argument("--min-detect", type=float, default=0.005)
    a = ap.parse_args()
    if not a.describe and not a.out:
        sys.exit("--out is required (or use --describe)")
    census = open_census(a.version)
    obs = read_obs(census, a.filter)
    if len(obs) == 0:
        sys.exit(f"No cells match: {a.filter}")
    print("Filter matches:")
    print_summary(obs)
    if a.describe:
        census.close()
        return
    s = stratified_sample(obs, a.max_cells, a.per_dataset_cap)
    print(f"Fetching {len(s):,} cells ...")
    adata = fetch_adata(census, s["soma_joinid"].to_numpy(), [c for c in OBS_COLS if c in obs and c != "soma_joinid"])
    slim, n_all = slim_genes(adata, a.min_detect, a.max_genes)
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    slim.write_h5ad(a.out, compression="gzip")
    prov = {"source": "CELLxGENE Census", "census_version": a.version, "filter": a.filter, "cells_matching": int(len(obs)),
            "cells_fetched": int(slim.n_obs), "genes_kept": int(slim.n_vars), "genes_total": n_all, "file": os.path.abspath(a.out)}
    print("PROVENANCE: " + json.dumps(prov))
    census.close()


if __name__ == "__main__":
    main()
