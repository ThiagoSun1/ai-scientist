#!/usr/bin/env python3
"""Tell the idea generator what data exists (single-cell PRIMARY data + bulk GEO SECONDARY data).

    python add_data_to_topic.py /path/to/work/AI-Scientist-v2 [/path/to/work/organoid_data]

Rewrites the 'Available data' section of ai_scientist/ideas/liver_organoid.md from SC_MANIFEST.json (primary) and
MANIFEST.json (secondary). The section sits between markers and is replaced on every run (idempotent).
"""
import json, os, pathlib, sys
import pandas as pd

repo = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
data = pathlib.Path(sys.argv[2] if len(sys.argv) > 2 else "/path/to/work/organoid_data")
topic = repo / "ai_scientist" / "ideas" / "organoid_atlas.md"
if not topic.exists():
    sys.exit(f"{topic} not found (run add_pubmed.py first)")
sc_path, bulk_path = data / "SC_MANIFEST.json", data / "MANIFEST.json"
if not sc_path.exists() and not bulk_path.exists():
    sys.exit("neither SC_MANIFEST.json nor MANIFEST.json found: prepare some data first")

START, END = "<!-- DATA-SECTION-START -->", "<!-- DATA-SECTION-END -->"
SKIP = {"title", "source_name", "platform"}
lines = [START, "", "## Available data (already downloaded; propose ONLY experiments these datasets can answer)", ""]
n_sets = 0
if sc_path.exists():
    lines.append("PRIMARY data: single-cell RNA-seq (use these first)")
    for d in json.load(open(sc_path))["scrna"]:
        n_sets += 1
        lines.append(f"- {d['name']}: {d['title']}. {d['n_cells']:,} cells x {d['n_genes']:,} genes.")
        for c in ("cell_type", "author_cell_type", "level_1", "disease", "tissue_type", "dataset_id", "donor_id", "assay", "development_stage"):
            v = d["obs_columns"].get(c)
            if v:
                lines.append(f"    {c} ({v['n_unique']} values): " + ", ".join(v["top"][:6]))
    lines.append("")
    lines.append("Beyond these files, the agent may query CELLxGENE Census for more human cells (other tissues or cell types) "
                 "through a provided helper. Ideas may therefore also use Census data, but nothing else.")
    lines.append("")
if bulk_path.exists():
    lines.append("SECONDARY data: bulk expression tables from GEO (use after the primary data)")
    for d in json.load(open(bulk_path))["datasets"]:
        n_sets += 1
        md = pd.read_csv(os.path.join(d["dir"], "metadata.csv"), index_col=0)
        scale = "log-scaled" if d.get("looks_log_scaled") else ("raw counts" if d.get("integer_valued") else "linear scale")
        lines.append(f"- {d['accession']}: {d['title'][:110]}. {d['n_samples']} samples, {d['n_features']} genes ({scale}).")
        for c in md.columns:
            if c in SKIP:
                continue
            vc = md[c].astype(str).value_counts()
            if 2 <= len(vc) <= len(md) // 2 and vc.min() >= 2:
                lines.append(f"    label '{c}': " + "; ".join(f"{k} (n={v})" for k, v in vc.head(8).items()))
    lines.append("")
lines += [
    "Notes for the proposal:",
    "- Single cells from one donor or dataset are not independent. Evaluate generalization by holding out whole donors or whole "
    "datasets (for example train on organoid cells and test on primary tissue), never random cells. In the bulk tables, all replicates "
    "of a condition must stay on the same side of a split.",
    "- Label sets differ between studies. Cross-study questions need a label that can be mapped (for example cell type names, or "
    "organoid versus primary tissue), not an assumed shared label.",
    "- The novelty of the idea will be checked against PubMed. The HEOCA paper (Nature Genetics 2025) already compared organoid and "
    "primary cell states, so propose something that goes beyond a straightforward re-analysis.",
    "- No lab experiments and no data other than the above.",
    "",
    END,
]
section = "\n".join(lines)
text = topic.read_text()
if START in text and END in text:
    a, b = text.index(START), text.index(END) + len(END)
    text = text[:a].rstrip() + "\n\n" + section + "\n" + text[b:].lstrip("\n")
else:
    text = text.rstrip() + "\n\n" + section + "\n"
topic.write_text(text)
print(f"[ok] updated {topic} with {n_sets} dataset(s)")
