#!/usr/bin/env python3
"""Second patch for prep_geo_data.py:  python patch_geo2.py prep_geo_data.py
  1. --positional (opt-in, pairing is printed), 2. preview of unreadable RAW.tar members, 3. MANIFEST.json merge."""
import pathlib, shutil, sys

p = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "prep_geo_data.py")
t = p.read_text()
if "_GEO2_PATCH" in t:
    sys.exit("[skip] already applied")


def sub(old, new, label):
    global t
    if t.count(old) != 1:
        sys.exit(f"[FAIL] {label}: anchor found {t.count(old)}x (expected 1); nothing changed")
    t = t.replace(old, new)


# 0. module-level switch
sub('COUNT_NAMES = [', 'POSITIONAL = False  # _GEO2_PATCH: set by --positional\nCOUNT_NAMES = [', "switch")

# 1. positional matching (opt-in, always prints the pairing)
sub('''        mapping, how = match_columns(list(num.columns), subset)
        if not mapping:
            print(f"    {f}: could not match its columns {list(num.columns)[:6]}... to the samples unambiguously; skipped")
            continue
''', '''        mapping, how = match_columns(list(num.columns), subset)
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
''', "positional")
sub('''    ap.add_argument("--inspect", action="store_true", help="only show samples and files of each dataset")
    a = ap.parse_args()
''', '''    ap.add_argument("--inspect", action="store_true", help="only show samples and files of each dataset")
    ap.add_argument("--positional", action="store_true",
                    help="if column names cannot be matched but the column count equals the sample count, pair them in order (the pairing is printed so you can verify it)")
    a = ap.parse_args()
    global POSITIONAL
    POSITIONAL = a.positional
''', "flag")

# 2. diagnostics for unreadable archives
sub('''        print(f"    {f}: the files inside could not be read as count tables; skipped")
''', '''        g0 = next(iter(items))
        raw0, base0 = items[g0]
        try:
            txt = (gzip.decompress(raw0) if base0.lower().endswith(".gz") else raw0).decode("utf-8", "replace")[:400]
        except Exception as e:
            txt = f"<could not decompress: {e}>"
        print(f"    {f}: the files inside could not be read as count tables; skipped. Example member {base0}, first lines:")
        for line in txt.splitlines()[:4]:
            print("        " + line[:150])
''', "archive preview")

# 3. merge MANIFEST.json
sub('''    with open(os.path.join(a.out, "MANIFEST.json"), "w") as f:
        json.dump({"datasets": done}, f, indent=2)
    print(f"\\nWrote {len(done)} dataset(s) and MANIFEST.json to {a.out}")
''', '''    mpath = os.path.join(a.out, "MANIFEST.json")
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
    print(f"\\nPrepared {len(done)} dataset(s) this run; MANIFEST.json now lists {len(merged)}: {', '.join(d['accession'] for d in merged)}")
''', "manifest merge")

try:
    compile(t, str(p), "exec")
except SyntaxError as e:
    sys.exit(f"[FAIL] result would not compile ({e}); nothing changed")
shutil.copy2(p, p.with_name(p.name + ".before_geo2"))
p.write_text(t)
print("[ok] prep_geo_data.py: --positional, archive preview, manifest merge")
