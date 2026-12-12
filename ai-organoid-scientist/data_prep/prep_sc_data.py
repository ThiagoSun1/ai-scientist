#!/usr/bin/env python3
"""Prepare the two PRIMARY single-cell sources for the AI Scientist.  Run it with the sc_venv python:

    python prep_sc_data.py                 # PLAN only: counts what exists, downloads nothing
    python prep_sc_data.py --fetch         # downloads, writes .h5ad files and SC_MANIFEST.json
    python prep_sc_data.py --fetch --source heoca_liver_organoid --max-cells 30000

Sources (both read through CELLxGENE Census):
  heoca_liver_organoid   cells of the Human Endoderm-derived Organoid Cell Atlas (HEOCA) whose tissue is liver / biliary.
                         If the HEOCA collection is not in this Census version, any liver organoid cells (tissue_type == organoid).
  census_liver_primary   primary human liver tissue cells (is_primary_data == True, tissue_type == tissue when available)
Each file: AnnData, X = raw counts, var_names = gene symbols, obs = cell_type, donor_id, dataset_id, disease, assay, ...
Cells are spread over datasets (per-dataset cap) so no single study dominates.
"""
import argparse, json, os, re, sys

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from census_fetch import (OBS_COLS, fetch_adata, open_census, print_summary, read_obs, slim_genes,  # noqa: E402
                          stratified_sample, summarize_obs)

HEOCA_COLLECTION = "b4d13dc2-9b75-401d-9d9a-6d1468c17d90"
LIVERISH = re.compile(r"liver|hepat|bile|biliary|cholangi", re.I)


def select_heoca(census, cols):
    ds = census["census_info"]["datasets"].read().concat().to_pandas()
    ids = list(ds.loc[ds["collection_id"] == HEOCA_COLLECTION, "dataset_id"])
    if ids:
        q = "dataset_id in [" + ", ".join(repr(i) for i in ids) + "]"
        obs = read_obs(census, q)
        mask = pd.Series(False, index=obs.index)
        for c in ("tissue_general", "tissue"):
            if c in obs:
                mask |= obs[c].astype(str).str.contains(LIVERISH)
        how = f"HEOCA collection ({len(ids)} datasets in Census), liver/biliary tissue"
        return obs[mask], how
    if "tissue_type" in cols:
        obs = read_obs(census, "tissue_type == 'organoid' and tissue_general == 'liver'")
        return obs, "HEOCA not in this Census version; using all liver organoid cells (tissue_type == organoid)"
    return pd.DataFrame(columns=["soma_joinid"]), "HEOCA not in Census and no tissue_type column: nothing to select"


def select_primary(census, cols):
    q = "tissue_general == 'liver'"
    if "is_primary_data" in cols:
        q += " and is_primary_data == True"
    if "tissue_type" in cols:
        q += " and tissue_type == 'tissue'"
    return read_obs(census, q), q


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default="/path/to/work/organoid_data")
    ap.add_argument("--version", default="latest")
    ap.add_argument("--fetch", action="store_true", help="actually download (default: plan only)")
    ap.add_argument("--source", choices=["heoca_liver_organoid", "census_liver_primary"], help="only this source")
    ap.add_argument("--max-cells", type=int, default=40000)
    ap.add_argument("--per-dataset-cap", type=int, default=6000)
    ap.add_argument("--max-genes", type=int, default=8000)
    ap.add_argument("--min-detect", type=float, default=0.005)
    a = ap.parse_args()

    print(f"== opening Census ({a.version})")
    census = open_census(a.version)
    cols = list(census["census_data"]["homo_sapiens"].obs.schema.names)
    manifest_path = os.path.join(a.out, "SC_MANIFEST.json")
    entries = []
    sources = [("heoca_liver_organoid", select_heoca, "HEOCA liver / biliary organoid cells"),
               ("census_liver_primary", select_primary, "Primary human liver tissue cells")]
    for name, fn, title in sources:
        if a.source and a.source != name:
            continue
        print(f"\n== {name}")
        obs, how = fn(census, cols)
        print(f"   selection: {how}")
        if len(obs) == 0:
            print("   NO CELLS FOUND for this source; skipping")
            continue
        print_summary(obs)
        sample = stratified_sample(obs, a.max_cells, a.per_dataset_cap)
        print(f"   plan: {len(sample):,} cells would be fetched (cap {a.per_dataset_cap:,} per dataset, {a.max_cells:,} total)")
        if not a.fetch:
            continue
        print("   fetching ...")
        adata = fetch_adata(census, sample["soma_joinid"].to_numpy(), [c for c in OBS_COLS if c in obs and c != "soma_joinid"])
        slim, n_all = slim_genes(adata, a.min_detect, a.max_genes)
        os.makedirs(os.path.join(a.out, "sc"), exist_ok=True)
        path = os.path.abspath(os.path.join(a.out, "sc", f"{name}.h5ad"))
        slim.write_h5ad(path, compression="gzip")
        print(f"   wrote {path}: {slim.n_obs:,} cells x {slim.n_vars:,} genes (of {n_all:,})")
        entries.append({"name": name, "kind": "scrna", "title": title, "path": path, "n_cells": int(slim.n_obs),
                        "n_genes": int(slim.n_vars), "selection": how, "census_version": a.version,
                        "obs_columns": summarize_obs(slim.obs)})
    census.close()
    if not a.fetch:
        print("\nPLAN ONLY. Nothing was downloaded. Re-run with --fetch to download these.")
        return
    if not entries:
        sys.exit("\nNothing was prepared.")
    old = []
    if os.path.exists(manifest_path):
        try:
            old = json.load(open(manifest_path)).get("scrna", [])
        except Exception:
            old = []
    names = {e["name"] for e in entries}
    merged = [e for e in old if e["name"] not in names and os.path.exists(e.get("path", ""))] + entries
    json.dump({"scrna": merged}, open(manifest_path, "w"), indent=2)
    print(f"\nSC_MANIFEST.json now lists {len(merged)} dataset(s): {', '.join(e['name'] for e in merged)}")


if __name__ == "__main__":
    main()
