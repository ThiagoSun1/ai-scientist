#!/usr/bin/env python3
"""Download and standardize public NCBI GEO expression datasets for the AI Scientist.

    python prep_geo_data.py GSE111111 GSE222222 --out /path/to/work/organoid_data
    python prep_geo_data.py GSE111111 --out DIR --max-features 3000 --no-supp
    python prep_geo_data.py GSE111111 GSE222222 --inspect       # only show what each dataset contains

Writes <out>/<GSE>/expression.csv.gz (rows = samples, columns = features), <out>/<GSE>/metadata.csv
and one <out>/MANIFEST.json. Expression comes from, in order:
  1. the GEO series matrix (microarray-style),
  2. supplementary count matrices whose columns can be matched to the samples (one file or several),
  3. one supplementary counts file per sample (files starting with the GSM id).
Column-to-sample matching is only accepted when it is unambiguous and one-to-one for >= 80% of samples.
Otherwise the dataset is skipped with the reason; labels are never guessed. Needs: requests, pandas, numpy.
"""
import argparse, gzip, io, json, os, re, sys, time
import numpy as np
import pandas as pd
import requests

BASE = "https://ftp.ncbi.nlm.nih.gov/geo/series"
SUPP_HINT = re.compile(r"(count|expr|fpkm|tpm|rpkm|norm|matrix|rna)", re.I)
SUPP_EXT = re.compile(r"\.(txt|tsv|csv|tab|counts|xls|xlsx)(\.gz)?$", re.I)
GENERIC = {"raw", "rawcounts", "counts", "count", "norm", "normalized", "expression", "expr", "matrix", "fpkm", "tpm",
           "rpkm", "rna", "seq", "rnaseq", "gene", "genes", "data", "processed", "deseq", "deseq2", "all", "table",
           "txt", "csv", "tsv", "xls", "xlsx", "gz", "tab"}
MAX_SUPP_BYTES = 300 * 1024 * 1024
MAX_PER_SAMPLE_BYTES = 80 * 1024 * 1024
POSITIONAL = False  # _GEO2_PATCH: set by --positional
MANUAL = {}  # _GEO4_PATCH: accession -> {column: sample title or GSM id}, set by --map
COUNT_NAMES = ["expected_count", "est_counts", "numreads", "readcount", "read_count", "count", "counts"]


def series_dir(acc):
    return f"{BASE}/{acc[:-3]}nnn/{acc}"


def http_get(url, tries=4):
    for i in range(tries):
        try:
            r = requests.get(url, timeout=180)
            if r.status_code == 404:
                return None
            r.raise_for_status()
            return r
        except requests.RequestException as e:
            if i == tries - 1:
                print(f"    request failed: {url} ({e})")
                return None
            time.sleep(2 ** i)


def file_size(url):
    try:
        h = requests.head(url, timeout=60, allow_redirects=True)
        return int(h.headers.get("Content-Length", 0) or 0)
    except Exception:
        return 0


def list_dir(url):
    r = http_get(url + "/")
    if r is None:
        return []
    return [h for h in re.findall(r'href="([^"?/][^"]*)"', r.text) if not h.startswith("http")]


def parse_series_matrix(text):
    """Return (series_title, metadata DataFrame indexed by GSM id, expression DataFrame or None)."""
    meta, table, in_table, title = {}, [], False, ""
    for line in text.splitlines():
        if line.startswith("!series_matrix_table_begin"):
            in_table = True
        elif line.startswith("!series_matrix_table_end"):
            in_table = False
        elif in_table:
            table.append(line)
        elif line.startswith("!Series_title"):
            title = line.split("\t", 1)[-1].strip().strip('"')
        elif line.startswith("!Sample_"):
            parts = line.split("\t")
            meta.setdefault(parts[0][len("!Sample_"):], []).append([v.strip().strip('"') for v in parts[1:]])
    if "geo_accession" not in meta:
        raise ValueError("no sample accessions found in series matrix")
    ids = meta["geo_accession"][0]
    cols = {"title": meta.get("title", [[""] * len(ids)])[0]}
    if "source_name_ch1" in meta:
        cols["source_name"] = meta["source_name_ch1"][0]
    if "platform_id" in meta:
        cols["platform"] = meta["platform_id"][0]
    for i, row in enumerate(meta.get("characteristics_ch1", [])):
        keys = {v.split(":", 1)[0].strip() for v in row if ":" in v}
        if len(keys) == 1:
            name, vals = keys.pop(), [v.split(":", 1)[1].strip() if ":" in v else v for v in row]
        else:
            name, vals = f"characteristics_{i}", row
        name = re.sub(r"\W+", "_", name).strip("_") or f"characteristics_{i}"
        while name in cols:
            name += "_2"
        cols[name] = vals
    md = pd.DataFrame(cols, index=ids)
    md.index.name = "sample_id"
    # a 'group' label from titles such as "HBorg_CON_1" / "KuLOs, recovery D2, rep2" (replicate number removed)
    grp = [re.sub(r"[\s_,\-]+(?:rep|replicate|r|sample|s)?[\s_\-]*\d+\s*$", "", str(x), flags=re.I).strip() for x in md["title"]]
    if 2 <= len(set(grp)) <= len(md) - 1 and "group_from_title" not in md.columns:
        md["group_from_title"] = grp
    expr = None
    if len(table) >= 3:
        df = pd.read_csv(io.StringIO("\n".join(table)), sep="\t", index_col=0)
        df = df.apply(pd.to_numeric, errors="coerce")
        expr = df.T
        expr.index = [str(i).strip('"') for i in expr.index]
    return title, md, expr


def norm(s):
    return re.sub(r"[^a-z0-9]", "", str(s).lower())


def match_columns(cols, md):
    """Map table columns to sample ids. Returns (mapping, method) or ({}, '') when not confident.
    Accepted only if one-to-one and covering >= 80% of the samples."""
    n = len(md)
    cols = [str(c) for c in cols]
    gsm = set(md.index)
    titles = {}
    for i, t in zip(md.index, md["title"]):
        titles.setdefault(t, []).append(i)
    keys = {}
    for i in md.index:
        ks = {norm(md.loc[i, "title"])}
        if "source_name" in md.columns:
            ks.add(norm(md.loc[i, "source_name"]))
        keys[i] = {k for k in ks if len(k) >= 3}
    norm_to_ids = {}
    for i, ks in keys.items():
        for k in ks:
            norm_to_ids.setdefault(k, set()).add(i)

    def by_gsm():
        return {c: c for c in cols if c in gsm}

    def by_title():
        return {c: titles[c][0] for c in cols if c in titles and len(titles[c]) == 1}

    def by_norm():
        out = {}
        for c in cols:
            ids = norm_to_ids.get(norm(c), set())
            if len(ids) == 1:
                out[c] = next(iter(ids))
        return out

    tokens = {}
    for i in md.index:
        words = set()
        for fld in ("title", "source_name"):
            if fld in md.columns:
                words |= {w.lower() for w in re.split(r"[^A-Za-z0-9]+", str(md.loc[i, fld])) if w}
        tokens[i] = words

    def by_word():
        """Column equals one whole word of exactly one sample's title (e.g. column 'P1' vs title '... organoid P1')."""
        out = {}
        for c in cols:
            nc = norm(c)
            hits = {i for i, ws in tokens.items() if nc in ws}
            if nc and len(hits) == 1:
                out[c] = next(iter(hits))
        return out

    def by_substring():
        out = {}
        for c in cols:
            nc = norm(c)
            if len(nc) < 3:
                continue
            hits = {i for i, ks in keys.items() if any(nc in k or k in nc for k in ks)}
            if len(hits) == 1:
                out[c] = next(iter(hits))
        return out

    for name, fn in (("GSM id", by_gsm), ("exact title", by_title), ("normalized title", by_norm), ("whole word in title", by_word), ("unique substring", by_substring)):
        m = fn()
        if len(m) >= 0.8 * n and len(set(m.values())) == len(m):
            return m, name
    return {}, ""


def _read_table(raw, fname):
    """Read a supplementary table. fname decides gzip; '.xls' files are usually tab-separated text."""
    compressed = fname.lower().endswith(".gz")
    comp = "gzip" if compressed else None
    for sep in ("\t", ",", ";"):
        try:
            df = pd.read_csv(io.BytesIO(raw), sep=sep, index_col=0, compression=comp, comment="#")
            if df.shape[1] >= 2:
                return df
        except Exception:
            continue
    base = fname.lower()[:-3] if compressed else fname.lower()
    if base.endswith((".xls", ".xlsx")):
        try:
            data = gzip.decompress(raw) if compressed else raw
            return pd.read_excel(io.BytesIO(data), index_col=0)
        except Exception as e:
            print(f"    could not read {fname} as Excel ({type(e).__name__}); is xlrd/openpyxl installed?")
    return None


def _read_counts_file(raw, fname):
    """Per-sample counts file (_GEO3_PATCH). Separator ('\\t', ',' or ';') and header/no-header are decided
    from the first line: if its last field is a number the file has no header row."""
    try:
        data = gzip.decompress(raw) if fname.lower().endswith(".gz") else raw
    except Exception:
        return None
    first = data.split(b"\n", 1)[0].decode("utf-8", "replace").rstrip("\r")
    for sep in ("\t", ",", ";"):
        fields = first.split(sep)
        if len(fields) < 2:
            continue
        last = fields[-1].strip().strip('"')
        try:
            float(last)
            headerless = True
        except ValueError:
            headerless = False
        try:
            df = pd.read_csv(io.BytesIO(data), sep=sep, header=None if headerless else 0, index_col=0, comment="#")
        except Exception:
            continue
        if headerless:
            df.columns = [f"col{c}" for c in df.columns]
        if df.shape[0] >= 1000 and df.shape[1] >= 1:
            return df
    return None


def _assemble(items, md):
    """items: {gsm: (raw_bytes, filename)} -> (samples x genes DataFrame, value-column names) or (None, set())."""
    cols, used = {}, set()
    for g, (raw, base) in items.items():
        df = _read_counts_file(raw, base)
        if df is None or df.shape[0] < 1000:
            continue
        lower = {str(c).lower(): c for c in df.columns}
        col = next((lower[n] for n in COUNT_NAMES if n in lower), None)
        if col is None:
            numeric = [c for c in df.columns if pd.to_numeric(df[c], errors="coerce").notna().mean() > 0.9]
            col = numeric[-1] if numeric else None
        if col is None:
            continue
        s = pd.to_numeric(df[col], errors="coerce")
        cols[g] = s[~s.index.duplicated()]
        used.add(str(col))
    if len(cols) >= 0.8 * len(md):
        return pd.DataFrame(cols).T, used
    return None, used


def _sample_words(md):
    words = {}
    for i in md.index:
        w = set()
        for fld in ("title", "source_name"):
            if fld in md.columns:
                w |= {x.lower() for x in re.split(r"[^A-Za-z0-9]+", str(md.loc[i, fld])) if x}
        words[i] = w
    return words


def read_supplementary(acc, md, no_supp):
    if no_supp:
        return None, ""
    files = list_dir(series_dir(acc) + "/suppl")
    gsm_re = re.compile(r"^(GSM\d+)")
    words = _sample_words(md)
    parts, sources, covered = [], [], set()
    # 2. count matrices (one file for all samples, or several files that each cover some samples)
    for f in [f for f in files if SUPP_EXT.search(f) and SUPP_HINT.search(f) and not gsm_re.match(f)]:
        url = f"{series_dir(acc)}/suppl/{f}"
        if file_size(url) > MAX_SUPP_BYTES:
            print(f"    skipping large supplementary file {f}")
            continue
        r = http_get(url)
        if r is None:
            continue
        df = _read_table(r.content, f)
        if df is None:
            continue
        num = df.apply(pd.to_numeric, errors="coerce").dropna(axis=1, how="all")
        if num.shape[1] < 3 or num.shape[0] < 1000:
            continue
        # words in the file name (e.g. 'HBorg' in GSE1_HBorg-rawcounts.xls.gz) narrow down which samples it may hold
        ftoks = {w.lower() for w in re.split(r"[^A-Za-z0-9]+", re.sub(r"\.(gz|txt|tsv|csv|xls|xlsx|tab|counts)", "", f, flags=re.I)) if w}
        ftoks = {w for w in ftoks if w not in GENERIC and not re.match(r"gse\d+$", w)}
        subset = md
        if ftoks:
            hit = [i for i in md.index if words[i] & ftoks]
            if 0 < len(hit) < len(md):
                subset = md.loc[hit]
        mapping, how = {}, ""
        if acc in MANUAL:
            t2i = {str(tt): i for i, tt in zip(md.index, md["title"])}
            cm = {}
            for col, target in MANUAL[acc].items():
                gid = target if target in md.index else t2i.get(target)
                if col in num.columns and gid is not None:
                    cm[col] = gid
            if len(cm) >= 0.8 * len(subset) and len(set(cm.values())) == len(cm):
                mapping, how = cm, "MANUAL MAP file"
                print(f"    {f}: using your --map file; pairing {len(cm)} columns. Check this:")
                for c, g in cm.items():
                    print(f"        {str(c):<26} -> {g}  {md.loc[g, 'title']}")
            else:
                print(f"    {f}: your --map file covers only {len(cm)} of the {num.shape[1]} columns; ignoring it for this file")
        if not mapping:
            mapping, how = match_columns(list(num.columns), subset)
        if not mapping and POSITIONAL and num.shape[1] == len(subset):
            mapping = dict(zip(list(num.columns), subset.index))
            how = "POSITION (check the pairing above)"
            print(f"    {f}: {num.shape[1]} columns = {len(subset)} samples; pairing them BY POSITION. Check this:")
            for c, g in mapping.items():
                print(f"        {str(c):<26} -> {g}  {subset.loc[g, 'title']}")
        if not mapping:
            hint = "  (try --positional if the order looks the same)" if num.shape[1] == len(subset) else ""
            print(f"    {f}: could not match its columns {list(num.columns)[:6]}... to the samples unambiguously; skipped{hint}")
            continue
        sub = num[list(mapping)].T
        sub.index = [mapping[c] for c in sub.index]
        sub = sub.loc[[i for i in sub.index if i not in covered]]
        if len(sub) == 0:
            continue
        print(f"    {f}: matched {len(mapping)} sample column(s) by {how}" + (f" (restricted to samples named like {sorted(ftoks)})" if subset is not md else ""))
        parts.append(sub)
        sources.append(f"{f} ({how})")
        covered |= set(sub.index)
        if len(covered) >= 0.8 * len(md) and len(parts) == 1 and subset is md:
            return parts[0], f"supplementary:{sources[0]}"
    if parts and len(covered) >= 0.8 * len(md):
        combined = pd.concat(parts, axis=0, join="inner")
        if combined.shape[1] >= 1000:
            print(f"    combined {len(parts)} files -> {combined.shape[0]} samples x {combined.shape[1]} shared genes")
            return combined, "supplementary:" + " + ".join(sources)
        print(f"    the {len(parts)} files share only {combined.shape[1]} genes; not combined")
    elif parts:
        print(f"    files matched only {len(covered)}/{len(md)} samples in total; not enough")
    # 3. one counts file per sample
    per = {}
    for f in files:
        m = gsm_re.match(f)
        if m and m.group(1) in md.index and SUPP_EXT.search(f):
            per.setdefault(m.group(1), f)
    if len(per) >= 0.8 * len(md):
        print(f"    found per-sample files for {len(per)}/{len(md)} samples; downloading ...")
        cols, used = {}, set()
        for g, f in per.items():
            url = f"{series_dir(acc)}/suppl/{f}"
            if file_size(url) > MAX_PER_SAMPLE_BYTES:
                print(f"    skipping large per-sample file {f}")
                continue
            r = http_get(url)
            df = _read_counts_file(r.content, f) if r is not None else None
            if df is None or df.shape[0] < 1000:
                continue
            lower = {str(c).lower(): c for c in df.columns}
            col = next((lower[n] for n in COUNT_NAMES if n in lower), None)
            if col is None:
                numeric = [c for c in df.columns if pd.to_numeric(df[c], errors="coerce").notna().mean() > 0.9]
                col = numeric[-1] if numeric else None
            if col is None:
                continue
            s = pd.to_numeric(df[col], errors="coerce")
            cols[g] = s[~s.index.duplicated()]
            used.add(str(col))
        if len(cols) >= 0.8 * len(md):
            expr = pd.DataFrame(cols).T
            print(f"    assembled {expr.shape[0]} samples x {expr.shape[1]} genes from per-sample files (value column: {', '.join(sorted(used))})")
            return expr, f"per-sample supplementary files (value column: {', '.join(sorted(used))})"
    # 4. a *_RAW.tar bundle with one counts file per sample (GEO's standard supplementary archive)
    import tarfile
    for f in [f for f in files if f.upper().endswith("_RAW.TAR")]:
        url = f"{series_dir(acc)}/suppl/{f}"
        size = file_size(url)
        if size > MAX_SUPP_BYTES:
            print(f"    {f} is {size / 1e6:.0f} MB; too large, skipped")
            continue
        r = http_get(url)
        if r is None:
            continue
        items = {}
        try:
            with tarfile.open(fileobj=io.BytesIO(r.content), mode="r:*") as tf:
                for mem in tf.getmembers():
                    base = os.path.basename(mem.name)
                    m = gsm_re.match(base)
                    if m and m.group(1) in md.index and mem.isfile() and SUPP_EXT.search(base):
                        items.setdefault(m.group(1), (tf.extractfile(mem).read(), base))
        except Exception as e:
            print(f"    could not open {f}: {e}")
            continue
        print(f"    {f}: found {len(items)} per-sample count files for {len(md)} samples")
        if len(items) < 0.8 * len(md):
            continue
        expr, used = _assemble(items, md)
        if expr is not None:
            print(f"    assembled {expr.shape[0]} samples x {expr.shape[1]} genes from {f} (value column: {', '.join(sorted(used))})")
            return expr, f"{f} per-sample files (value column: {', '.join(sorted(used))})"
        g0 = next(iter(items))
        raw0, base0 = items[g0]
        try:
            txt = (gzip.decompress(raw0) if base0.lower().endswith(".gz") else raw0).decode("utf-8", "replace")[:400]
        except Exception as e:
            txt = f"<could not decompress: {e}>"
        print(f"    {f}: the files inside could not be read as count tables; skipped. Example member {base0}, first lines:")
        for line in txt.splitlines()[:4]:
            print("        " + line[:150])
    return None, ""


def describe_meta(md):
    out = {}
    for c in md.columns:
        vals = md[c].astype(str)
        n = vals.nunique()
        if 1 < n <= min(30, len(md) - 1) or c in ("title", "source_name"):
            out[c] = {"n_unique": int(n), "examples": vals.value_counts().index[:6].tolist()}
        if len(out) >= 12:
            break
    return out


def load_md(acc):
    sdir = series_dir(acc)
    mats = [f for f in list_dir(sdir + "/matrix") if f.endswith("series_matrix.txt.gz")]
    title, md, expr, source = "", None, None, ""
    for m in mats:
        r = http_get(f"{sdir}/matrix/{m}")
        if r is None:
            continue
        title, md, e = parse_series_matrix(gzip.decompress(r.content).decode("utf-8", "replace"))
        if e is not None and e.shape[1] >= 100:
            expr, source = e, f"series_matrix:{m}"
            break
    return mats, title, md, expr, source


def inspect(acc):
    print(f"\n==== {acc}")
    mats, title, md, expr, _ = load_md(acc)
    if md is None:
        print("  no series matrix file found")
        return
    print(f"  title: {title}\n  samples: {len(md)}; series matrix has expression table: {expr is not None}")
    print("  sample ids / titles (first 8):")
    for i, t in list(zip(md.index, md["title"]))[:8]:
        print(f"    {i}  {t}")
    print("  metadata columns:", {c: md[c].nunique() for c in md.columns})
    files = list_dir(series_dir(acc) + "/suppl")
    print(f"  supplementary files ({len(files)}):")
    for f in files[:30]:
        print(f"    {f}   {file_size(series_dir(acc) + '/suppl/' + f) / 1e6:.1f} MB")
    shown = 0
    for f in files:
        if shown >= 2 or not SUPP_EXT.search(f) or re.match(r"^GSM\d+", f):
            continue
        url = f"{series_dir(acc)}/suppl/{f}"
        if file_size(url) > 50 * 1024 * 1024:
            continue
        r = http_get(url)
        df = _read_table(r.content, f) if r is not None else None
        if df is not None:
            print(f"  table {f}: {df.shape[0]} rows x {df.shape[1]} columns; first columns: {list(df.columns)[:10]}")
            shown += 1


def prep(acc, out_dir, max_features, no_supp):
    print(f"\n== {acc}")
    mats, title, md, expr, source = load_md(acc)
    if not mats:
        print("    no series matrix file found")
        return None
    if md is None:
        return None
    if expr is None:
        print("    series matrix has no expression table; looking for supplementary files ...")
        expr, source = read_supplementary(acc, md, no_supp)
    if expr is None:
        print("    SKIPPED: could not obtain an expression table matched to the samples")
        return None
    expr = expr.loc[[i for i in expr.index if i in md.index]]
    md = md.loc[expr.index]
    expr = expr.loc[:, [c for c in expr.columns if not str(c).startswith("__")]]
    n_orig = expr.shape[1]
    expr = expr.loc[:, expr.isna().mean() <= 0.2]
    expr = expr.fillna(expr.median())
    expr = expr.loc[:, expr.var() > 0]
    if expr.shape[1] > max_features:
        expr = expr[expr.var().nlargest(max_features).index]
    d = os.path.join(out_dir, acc)
    os.makedirs(d, exist_ok=True)
    expr.round(4).to_csv(os.path.join(d, "expression.csv.gz"), index_label="sample_id")
    md.to_csv(os.path.join(d, "metadata.csv"))
    vmax = float(np.nanmax(expr.values))
    integer_valued = bool(np.allclose(expr.values, np.round(expr.values)))  # raw counts are integers
    print(f"    OK: {expr.shape[0]} samples x {expr.shape[1]} features (of {n_orig}); source {source}")
    return {
        "accession": acc, "title": title, "dir": os.path.abspath(d), "source": source,
        "n_samples": int(expr.shape[0]), "n_features": int(expr.shape[1]), "n_features_original": int(n_orig),
        "looks_log_scaled": bool(vmax < 100 and not integer_valued), "integer_valued": integer_valued, "value_range": [float(np.nanmin(expr.values)), vmax],
        "metadata_columns": describe_meta(md),
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("accessions", nargs="+", help="GEO series accessions, e.g. GSE111111")
    ap.add_argument("--out", help="output folder (required unless --inspect)")
    ap.add_argument("--max-features", type=int, default=5000)
    ap.add_argument("--no-supp", action="store_true", help="only use the series matrix")
    ap.add_argument("--inspect", action="store_true", help="only show samples and files of each dataset")
    ap.add_argument("--positional", action="store_true",
                    help="if column names cannot be matched but the column count equals the sample count, pair them in order (the pairing is printed so you can verify it)")
    ap.add_argument("--map", help="JSON file {accession: {column: sample title or GSM id}} with explicit pairings")
    a = ap.parse_args()
    global POSITIONAL, MANUAL
    POSITIONAL = a.positional
    if a.map:
        MANUAL = json.load(open(a.map))
    accs = [x.strip().upper() for x in a.accessions]
    if a.inspect:
        for acc in accs:
            inspect(acc)
        return
    if not a.out:
        sys.exit("--out is required (or use --inspect)")
    os.makedirs(a.out, exist_ok=True)
    done = [x for x in (prep(acc, a.out, a.max_features, a.no_supp) for acc in accs) if x]
    if not done:
        sys.exit("\nNo dataset could be prepared. Run again with --inspect to see what the datasets contain.")
    mpath = os.path.join(a.out, "MANIFEST.json")
    old = []
    if os.path.exists(mpath):
        try:
            old = json.load(open(mpath)).get("datasets", [])
        except Exception:
            old = []
    new_ids = {d["accession"] for d in done}
    merged = [d for d in old if d["accession"] not in new_ids and os.path.isdir(d.get("dir", ""))] + done
    with open(mpath, "w") as f:
        json.dump({"datasets": merged}, f, indent=2)
    print(f"\nPrepared {len(done)} dataset(s) this run; MANIFEST.json now lists {len(merged)}: {', '.join(d['accession'] for d in merged)}")
    missing = [x for x in accs if x not in {d['accession'] for d in done}]
    if missing:
        print("Not prepared:", ", ".join(missing))


if __name__ == "__main__":
    main()
