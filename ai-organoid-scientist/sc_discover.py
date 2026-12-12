#!/usr/bin/env python3
"""READ-ONLY look at what CELLxGENE Census and the HEOCA organoid atlas contain for liver. No big downloads.

    pip install cellxgene-census            # once (also installs tiledbsoma, anndata)
    python sc_discover.py                   # Census 'latest'
    python sc_discover.py --version stable --tissue liver
Run it with:  python sc_discover.py 2>&1 | tee ~/sc_discover.log
"""
import argparse, os, sys, urllib.parse

HEOCA_COLLECTION = "b4d13dc2-9b75-401d-9d9a-6d1468c17d90"


def open_census(version):
    import cellxgene_census
    try:
        return cellxgene_census.open_soma(census_version=version)
    except Exception as e:
        first = e
        print(f"  direct open failed: {type(e).__name__}: {str(e)[:200]}")
    proxy = os.environ.get("https_proxy") or os.environ.get("HTTPS_PROXY") or os.environ.get("http_proxy") or os.environ.get("HTTP_PROXY")
    if not proxy:
        raise first
    import tiledbsoma
    u = urllib.parse.urlparse(proxy if "//" in proxy else "http://" + proxy)
    cfg = {"vfs.s3.proxy_host": u.hostname, "vfs.s3.proxy_port": str(u.port or 3128), "vfs.s3.proxy_scheme": u.scheme or "http"}
    print(f"  retrying with proxy {u.hostname}:{u.port} for the S3 data")
    ctx = tiledbsoma.SOMATileDBContext(tiledb_config=cfg)
    return cellxgene_census.open_soma(census_version=version, context=ctx)


def top(series, n=15):
    vc = series.astype(str).value_counts()
    return ", ".join(f"{k} ({v})" for k, v in vc.head(n).items()) + (f", ... +{len(vc) - n} more" if len(vc) > n else "")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--version", default="latest", help="Census version: latest, stable or a date like 2025-01-30")
    ap.add_argument("--tissue", default="liver", help="tissue_general value for the primary-tissue summary")
    a = ap.parse_args()
    try:
        import cellxgene_census  # noqa: F401
    except ImportError:
        sys.exit("cellxgene_census is not installed.  Run:  pip install cellxgene-census")
    import pandas as pd

    print(f"== opening Census ({a.version}) ...")
    census = open_census(a.version)
    print("   opened OK:", census["census_info"]["summary"].read().concat().to_pandas().head(6).to_string(index=False))

    human = census["census_data"]["homo_sapiens"]
    cols = list(human.obs.schema.names)
    print(f"\n== obs columns available ({len(cols)}):\n   {', '.join(cols)}")

    ds = census["census_info"]["datasets"].read().concat().to_pandas()
    print(f"\n== Census holds {len(ds)} datasets; HEOCA collection ({HEOCA_COLLECTION[:8]}...):")
    heoca = ds[ds["collection_id"] == HEOCA_COLLECTION]
    if len(heoca):
        print(heoca[["dataset_id", "dataset_title", "dataset_total_cell_count"]].to_string(index=False))
    else:
        print("   NOT in this Census version. Datasets whose title mentions organoid:")
        org = ds[ds["dataset_title"].str.contains("organoid", case=False, na=False)]
        print(org[["collection_name", "dataset_title", "dataset_total_cell_count"]].head(15).to_string(index=False) if len(org) else "   (none)")
        print("   -> the atlas can instead be downloaded as an h5ad from its CELLxGENE collection page.")

    want = [c for c in ["dataset_id", "cell_type", "disease", "assay", "tissue", "donor_id", "tissue_type", "development_stage"] if c in cols]
    filt = f"tissue_general == '{a.tissue}' and is_primary_data == True" if "is_primary_data" in cols else f"tissue_general == '{a.tissue}'"
    print(f"\n== reading cell metadata for: {filt}   (columns {want})")
    obs = human.obs.read(value_filter=filt, column_names=want).concat().to_pandas()
    print(f"   {len(obs):,} cells | {obs['dataset_id'].nunique()} datasets | "
          f"{obs['donor_id'].nunique() if 'donor_id' in obs else '?'} donors")
    for c in ("tissue_type", "disease", "assay", "cell_type"):
        if c in obs:
            print(f"   {c}: {top(obs[c])}")

    if len(heoca) and "tissue_general" in cols:
        ids = list(heoca["dataset_id"])
        q = "dataset_id in [" + ", ".join(repr(i) for i in ids) + "]"
        hcols = [c for c in ["tissue_general", "tissue", "cell_type", "disease", "tissue_type"] if c in cols]
        h = human.obs.read(value_filter=q, column_names=hcols).concat().to_pandas()
        print(f"\n== HEOCA cells inside Census: {len(h):,}")
        for c in ("tissue_general", "tissue_type", "disease"):
            if c in h:
                print(f"   {c}: {top(h[c], 12)}")
        if "tissue_general" in h:
            liv = h[h["tissue_general"].astype(str).str.contains("liver|biliary|hepat", case=False)]
            print(f"   liver/biliary-related cells: {len(liv):,}")
            if "cell_type" in liv and len(liv):
                print(f"   their cell types: {top(liv['cell_type'], 15)}")
    census.close()
    print("\n== done. Send me this output (tee ~/sc_discover.log).")


if __name__ == "__main__":
    main()
