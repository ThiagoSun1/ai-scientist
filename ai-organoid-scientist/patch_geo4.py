#!/usr/bin/env python3
"""Fourth patch for prep_geo_data.py:  python patch_geo4.py prep_geo_data.py
Adds  --map FILE.json : explicit column -> sample mapping, e.g.
    {"GSE302458": {"IL6-1": "with IL6 biol rep 1", ...}}   (value = sample TITLE or GSM id). Takes precedence over matching."""
import pathlib, shutil, sys

p = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "prep_geo_data.py")
t = p.read_text()
if "_GEO4_PATCH" in t:
    sys.exit("[skip] already applied")


def sub(old, new, label):
    global t
    if t.count(old) != 1:
        sys.exit(f"[FAIL] {label}: anchor found {t.count(old)}x (expected 1); nothing changed")
    t = t.replace(old, new)


sub("POSITIONAL = False  # _GEO2_PATCH: set by --positional\n",
    "POSITIONAL = False  # _GEO2_PATCH: set by --positional\nMANUAL = {}  # _GEO4_PATCH: accession -> {column: sample title or GSM id}, set by --map\n", "switch")

sub('''        mapping, how = match_columns(list(num.columns), subset)
        if not mapping and POSITIONAL and num.shape[1] == len(subset):''', '''        mapping, how = {}, ""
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
        if not mapping and POSITIONAL and num.shape[1] == len(subset):''', "manual map")

sub('''    a = ap.parse_args()
    global POSITIONAL
    POSITIONAL = a.positional
''', '''    ap.add_argument("--map", help="JSON file {accession: {column: sample title or GSM id}} with explicit pairings")
    a = ap.parse_args()
    global POSITIONAL, MANUAL
    POSITIONAL = a.positional
    if a.map:
        MANUAL = json.load(open(a.map))
''', "flag")

try:
    compile(t, str(p), "exec")
except SyntaxError as e:
    sys.exit(f"[FAIL] result would not compile ({e}); nothing changed")
shutil.copy2(p, p.with_name(p.name + ".before_geo4"))
p.write_text(t)
print("[ok] prep_geo_data.py: --map FILE.json (explicit column -> sample mapping)")
