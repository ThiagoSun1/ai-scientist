#!/usr/bin/env python3
"""Third patch for prep_geo_data.py:  python patch_geo3.py prep_geo_data.py

Count files separated by ';' (e.g. 'GENEID;1' / 'A1BG__chr19;5') are now read, and the header/no-header
decision for per-sample count files is made from the first line instead of by trial and error.
Idempotent; backup: prep_geo_data.py.before_geo3
"""
import pathlib, shutil, sys

p = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "prep_geo_data.py")
t = p.read_text()
if "_GEO3_PATCH" in t:
    sys.exit("[skip] already applied")

# 1. matrices: also try ';'
old = '''    for sep in ("\\t", ","):
        try:
            df = pd.read_csv(io.BytesIO(raw), sep=sep, index_col=0, compression=comp, comment="#")'''
new = '''    for sep in ("\\t", ",", ";"):
        try:
            df = pd.read_csv(io.BytesIO(raw), sep=sep, index_col=0, compression=comp, comment="#")'''
if t.count(old) != 1:
    sys.exit(f"[FAIL] matrix reader anchor found {t.count(old)}x; nothing changed")
t = t.replace(old, new)

# 2. per-sample reader: replace the whole function
start = t.index("def _read_counts_file(raw, fname):")
end = t.index("def _assemble(items, md):")
new_fn = '''def _read_counts_file(raw, fname):
    """Per-sample counts file (_GEO3_PATCH). Separator ('\\\\t', ',' or ';') and header/no-header are decided
    from the first line: if its last field is a number the file has no header row."""
    try:
        data = gzip.decompress(raw) if fname.lower().endswith(".gz") else raw
    except Exception:
        return None
    first = data.split(b"\\n", 1)[0].decode("utf-8", "replace").rstrip("\\r")
    for sep in ("\\t", ",", ";"):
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


'''
t = t[:start] + new_fn + t[end:]
try:
    compile(t, str(p), "exec")
except SyntaxError as e:
    sys.exit(f"[FAIL] result would not compile ({e}); nothing changed")
shutil.copy2(p, p.with_name(p.name + ".before_geo3"))
p.write_text(t)
print("[ok] prep_geo_data.py: ';'-separated files and first-line header detection")
