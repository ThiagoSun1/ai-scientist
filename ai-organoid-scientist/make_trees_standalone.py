#!/usr/bin/env python3
"""Make the experiment-tree pages work offline: download the 4 library files they load from cdnjs and build them into each page.
Run on the cluster (it has internet through the proxy), then copy the zip to your Mac.
    python make_trees_standalone.py [<run folder>] [--out /path/to/output/exports/experiment_trees_standalone.zip]
"""
import argparse, glob, os, re, sys, urllib.request, zipfile
ap = argparse.ArgumentParser()
ap.add_argument("run", nargs="?", default="/path/to/output/experiments/2026-12-02_22-03-26_regulatory_wiring_fidelity_organoid_tissue_attempt_0")
ap.add_argument("--out", default="/path/to/output/exports/experiment_trees_standalone.zip")
ap.add_argument("--libdir", default=None, help="folder with already-downloaded copies (testing)")
a = ap.parse_args()
base = os.path.join(a.run, "logs", "0-run")
pages = sorted(glob.glob(os.path.join(base, "unified_tree_viz.html")) + glob.glob(os.path.join(base, "stage_*", "tree_plot.html")))
if not pages: sys.exit(f"no tree pages found under {base}")
cache = {}
def fetch(url):
    if url in cache: return cache[url]
    if a.libdir:
        data = open(os.path.join(a.libdir, os.path.basename(url)), encoding="utf-8").read()
    else:
        print("downloading", url)
        data = urllib.request.urlopen(url, timeout=60).read().decode("utf-8")
    cache[url] = data; return data
def standalone(html):
    def js(m): return "<script>" + fetch(m.group(1)).replace("</script", "<\\/script") + "</script>"
    def css(m): return "<style>" + fetch(m.group(1)) + "</style>"
    html = re.sub(r'<script[^>]*\ssrc="(https://cdnjs[^"]+)"[^>]*>\s*</script>', js, html)
    html = re.sub(r'<link[^>]*\shref="(https://cdnjs[^"]+\.css)"[^>]*>', css, html)
    return html
os.makedirs(os.path.dirname(a.out), exist_ok=True)
with zipfile.ZipFile(a.out, "w", zipfile.ZIP_DEFLATED) as z:
    for p in pages:
        t = open(p, encoding="utf-8", errors="replace").read(); n = standalone(t)
        left = re.findall(r'(?:src|href)="(https?://[^"]+)"', n)
        arc = os.path.relpath(p, base); z.writestr(arc, n)
        print(f"{arc}: {len(t)//1000} KB -> {len(n)//1000} KB; external links left: {left or 'none'}")
print("\nwrote", a.out)
