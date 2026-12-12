#!/usr/bin/env python3
"""Correct the numbers in the run's idea text using the values the code printed. Idempotent. Backups: <file>.before_facts
    python fix_idea_facts.py experiments/<run folder>
"""
import json, pathlib, re, shutil, sys
run = pathlib.Path(sys.argv[1])
FACTS = ("VERIFIED FACTS FROM THE RUN LOGS (these override every other number in this text; use only these for dataset sizes): "
         "organoid cells with cell_type epithelial cell = 23,667; tissue cells with cell_type hepatocyte or periportal region hepatocyte = 10,938 "
         "(the centrilobular label was NOT used); genes shared by both datasets = 5,935 (each input file had 8,000 genes before the intersection); "
         "gene pairs = 17,609,145; number of donors, number of protocols and software versions were NOT recorded, so do not state them.")
SUBS = [(r"13,?118 cells, 8 datasets, 110 donors", "10,938 cells"), (r"13,?118", "10,938"), (r"23,667 cells, 6 protocols", "23,667 cells"),
        (r"hepatocyte \+ periportal hepatocyte \+ centrilobular hepatocyte", "hepatocyte + periportal region hepatocyte"),
        (r"8,000[- ]shared genes", "5,935 shared genes"), (r"8,000-gene", "5,935-gene"), (r"8,000 genes", "5,935 genes"), (r"\b8000 genes", "5935 genes"),
        (r"\b6 (?:organoid )?protocols", "the available organoid protocols"), (r"\b110 donors", "the donors")]
def fix(s):
    for a, b in SUBS:
        s = re.sub(a, b, s)
    return s
def walk(o):
    if isinstance(o, str): return fix(o)
    if isinstance(o, list): return [walk(x) for x in o]
    if isinstance(o, dict): return {k: walk(v) for k, v in o.items()}
    return o
for name in ("idea.md", "idea.json"):
    p = run / name
    t = p.read_text()
    if "VERIFIED FACTS FROM THE RUN LOGS" in t:
        print(f"[ok-already] {name}"); continue
    if name == "idea.md":
        n = FACTS + "\n\n" + fix(t); body = fix(t)
    else:
        d = walk(json.loads(t)); d["Verified_Facts"] = FACTS; n = json.dumps(d, indent=4); body = json.dumps(walk(json.loads(t)))
    b = p.with_name(p.name + ".before_facts")
    if not b.exists(): shutil.copy2(p, b)
    p.write_text(n)
    left = [x for x in ("13,118", "110 donors", "6 protocols", "6 organoid protocols", "8,000 shared", "8,000-gene") if x in body]
    print(f"[edit] {name}: corrected; wrong phrases still present: {left or 'none'}")
