#!/usr/bin/env python3
"""Compute DATA FACTS from the actual single-cell files and put them into the topic file, so the idea generator only
proposes ideas the data can support. Re-running replaces the old facts section.
    python data_facts.py [--topic ai_scientist/ideas/liver_organoid.md] [--manifest /path/to/work/organoid_data/SC_MANIFEST.json]
Reads only the cell annotations (obs), not the expression values. Also writes data_facts.md next to the topic file.
"""
import argparse, json, os, re

START, END = "<!-- DATA_FACTS_START -->", "<!-- DATA_FACTS_END -->"
STUDY_COLS = ("publication", "dataset_id", "study", "STUDY")
CLASS_COLS = ("level_2", "cell_type")
FETAL = re.compile(r"carnegie|fetal|embryo|week post-fertilization|gestation", re.I)


def facts_for(name, title, obs, min_cells=200):
    out = [f"### {name} ({len(obs):,} cells)", f"{title}"]
    study = next((c for c in STUDY_COLS if c in obs.columns), None)
    donor = "donor_id" if "donor_id" in obs.columns else None
    cls = next((c for c in CLASS_COLS if c in obs.columns), None)
    cols = [c for c in obs.columns if obs[c].astype(str).nunique() <= 60]
    out.append("Annotation columns: " + ", ".join(f"`{c}` ({obs[c].astype(str).nunique()} values)" for c in obs.columns))
    if not study:
        out.append("- No study column: per-study analysis is NOT possible with this file.")
    if not donor:
        out.append("- No donor column: per-donor analysis is NOT possible with this file.")
    if cls:
        vc = obs[cls].astype(str).value_counts()
        out.append(f"- Cell classes in `{cls}`: " + "; ".join(f"{k} {v:,}" for k, v in vc.head(25).items()))
    if "development_stage" in obs.columns:
        fetal = obs["development_stage"].astype(str).str.contains(FETAL)
        if fetal.any():
            out.append(f"- Fetal cells (development_stage): {int(fetal.sum()):,}; adult/other: {int((~fetal).sum()):,}. Keep them apart.")
            if cls:
                fv = obs.loc[fetal, cls].astype(str).value_counts().head(8)
                out.append("  - fetal cell classes: " + "; ".join(f"{k} {v:,}" for k, v in fv.items()))
    if study and cls:
        ct = obs.groupby([obs[cls].astype(str), obs[study].astype(str)]).size().unstack(fill_value=0)
        out.append(f"- Cells per `{cls}` x `{study}` (only classes with >= {min_cells} cells in total):")
        for k in ct.index:
            row = ct.loc[k]
            if row.sum() < min_cells:
                continue
            ok = row[row >= min_cells]
            out.append(f"  - {k}: {int(row.sum()):,} cells in {int((row > 0).sum())} {study} value(s); "
                       f"{len(ok)} with >= {min_cells} cells" + (f" ({', '.join(f'{s} {int(v):,}' for s, v in ok.items())})" if len(ok) else ""))
    if donor:
        nd = obs[donor].astype(str).nunique()
        line = f"- Donors: {nd}"
        if study:
            dps = obs.groupby(obs[study].astype(str))[donor].nunique()
            line += " (" + ", ".join(f"{s} {int(v)}" for s, v in dps.items()) + ")"
        out.append(line)
        if cls:
            for k in obs[cls].astype(str).value_counts().head(3).index:
                per = obs[obs[cls].astype(str) == k].groupby(obs[donor].astype(str)).size()
                out.append(f"  - donors with >= 50 '{k}' cells: {int((per >= 50).sum())} (of {nd})")
    for c in ("assay", "suspension_type", "disease", "tissue"):
        if c in cols and c in obs.columns:
            vc = obs[c].astype(str).value_counts()
            out.append(f"- `{c}`: " + "; ".join(f"{k} {v:,}" for k, v in vc.head(8).items()))
    return out


def build(entries, load_obs):
    lines = [START, "## DATA FACTS (computed from the files; ideas must fit these)",
             "Every idea must be computable with these files and columns. If an analysis needs a column, a cell class, a "
             "number of studies or donors that is not listed here, it is NOT possible: do not propose it. Prefer ideas whose "
             "first working version is simple (one clear comparison on matched cell classes, with a chance-level control) "
             "over ideas that need many derived scores. Novelty can come from a careful, well-controlled question on this "
             "data; it does not require a complicated new metric.", ""]
    for e in entries:
        try:
            obs = load_obs(e["path"])
        except Exception as ex:
            lines += [f"### {e['name']}", f"(could not be read: {ex})", ""]; continue
        lines += facts_for(e["name"], e.get("title", ""), obs) + [""]
    lines.append(END)
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--topic", default="ai_scientist/ideas/liver_organoid.md")
    ap.add_argument("--manifest", default="/path/to/work/organoid_data/SC_MANIFEST.json")
    a = ap.parse_args()
    import anndata as ad
    entries = json.load(open(a.manifest))["scrna"]
    text = build(entries, lambda p: ad.read_h5ad(p, backed="r").obs)
    open(os.path.join(os.path.dirname(a.topic) or ".", "data_facts.md"), "w").write(text + "\n")
    t = open(a.topic).read()
    t = re.sub(re.escape(START) + r".*?" + re.escape(END), "", t, flags=re.S).rstrip("\n")
    open(a.topic, "w").write(t + "\n\n" + text + "\n")
    print(text)
    print(f"\n[ok] facts written into {a.topic} (and data_facts.md)")


if __name__ == "__main__":
    main()
