#!/usr/bin/env python3
"""Add *_RAW.tar support and headerless count files to prep_geo_data.py.  Usage: python patch_rawtar.py prep_geo_data.py"""
import pathlib, shutil, sys

p = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "prep_geo_data.py")
t = p.read_text()
if "_RAWTAR_PATCH" in t:
    sys.exit("[skip] already applied")


def sub(old, new, label):
    global t
    if t.count(old) != 1:
        sys.exit(f"[FAIL] {label}: anchor found {t.count(old)}x (expected 1); nothing changed")
    t = t.replace(old, new)


# A. the 'not supported yet' message goes away
sub('''    if any(f.upper().endswith("_RAW.TAR") for f in files) and not any(SUPP_EXT.search(f) for f in files):
        print("    only a *_RAW.tar archive is available (not supported yet)")
''', "", "raw.tar message")

# B. helper that also reads headerless count files
sub('''def _sample_words(md):''', '''def _read_counts_file(raw, fname):
    """Per-sample counts file; handles files with or without a header row (_RAWTAR_PATCH)."""
    df = _read_table(raw, fname)
    if df is not None and df.shape[0] >= 1000 and pd.to_numeric(df.iloc[:, -1], errors="coerce").notna().mean() > 0.9:
        return df
    comp = "gzip" if fname.lower().endswith(".gz") else None
    for sep in ("\\t", ","):
        try:
            d2 = pd.read_csv(io.BytesIO(raw), sep=sep, header=None, index_col=0, compression=comp, comment="#")
            if d2.shape[1] >= 1 and d2.shape[0] >= 1000:
                d2.columns = [f"col{c}" for c in d2.columns]
                return d2
        except Exception:
            continue
    return df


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


def _sample_words(md):''', "helper")

# C. the per-sample files listed on the FTP use the headerless-aware reader
sub('''            df = _read_table(r.content, f) if r is not None else None
            if df is None or df.shape[0] < 1000:''', '''            df = _read_counts_file(r.content, f) if r is not None else None
            if df is None or df.shape[0] < 1000:''', "per-sample reader")

# D. RAW.tar block at the end of read_supplementary
sub('''            return expr, f"per-sample supplementary files (value column: {', '.join(sorted(used))})"
    return None, ""
''', '''            return expr, f"per-sample supplementary files (value column: {', '.join(sorted(used))})"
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
        print(f"    {f}: the files inside could not be read as count tables; skipped")
    return None, ""
''', "raw.tar block")

# E. drop htseq bookkeeping rows (__no_feature, __ambiguous, ...) from the gene list
sub("""    n_orig = expr.shape[1]
    expr = expr.loc[:, expr.isna().mean() <= 0.2]""", """    expr = expr.loc[:, [c for c in expr.columns if not str(c).startswith("__")]]
    n_orig = expr.shape[1]
    expr = expr.loc[:, expr.isna().mean() <= 0.2]""", "htseq rows")

try:
    compile(t, str(p), "exec")
except SyntaxError as e:
    sys.exit(f"[FAIL] result would not compile ({e}); nothing changed")
shutil.copy2(p, p.with_name(p.name + ".before_rawtar"))
p.write_text(t)
print("[ok] prep_geo_data.py: _RAW.tar and headerless count files supported")
