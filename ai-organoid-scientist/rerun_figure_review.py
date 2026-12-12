#!/usr/bin/env python3
"""Rerun ONLY the figure/caption review of the finished paper (run from the AI-Scientist-v2 folder, with the TeX modules loaded).
    python rerun_figure_review.py experiments/<run folder> [--model ollama/ais-review]
"""
import argparse, json, os, os.path as osp, sys
ap = argparse.ArgumentParser()
ap.add_argument("idea_dir"); ap.add_argument("--model", default="ollama/ais-review")
a = ap.parse_args()
idea_dir = osp.abspath(a.idea_dir.rstrip("/"))
os.environ["AI_SCIENTIST_ROOT"] = os.getcwd(); sys.path.insert(0, os.getcwd())
from launch_scientist_bfts import find_pdf_path_for_review
from ai_scientist.llm import create_client
from ai_scientist.perform_vlm_review import perform_imgs_cap_ref_review
pdf = find_pdf_path_for_review(idea_dir)
if not pdf or not osp.exists(pdf):
    sys.exit("No PDF found in " + idea_dir)
print("Reviewing figures and captions of:", pdf)
client, client_model = create_client(a.model)
res = perform_imgs_cap_ref_review(client, client_model, pdf)
out = osp.join(idea_dir, "review_img_cap_ref.json")
json.dump(res, open(out, "w"), indent=4)
print("Wrote", out)
