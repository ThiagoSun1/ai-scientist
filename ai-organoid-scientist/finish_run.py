#!/usr/bin/env python3
"""Finish a run that crashed AFTER the experiments (e.g. in overall_summarize)."""
import argparse, glob, json, os, os.path as osp, pickle, shutil, sys
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("idea_dir")
ap.add_argument("--writeup-type", default="normal", choices=["normal", "icbinb"])
ap.add_argument("--writeup-retries", type=int, default=3)
ap.add_argument("--num_cite_rounds", type=int, default=5)
ap.add_argument("--model_agg_plots", default="ollama/qwen3-16cpu")
ap.add_argument("--model_writeup", default="ollama/qwen3-16cpu")
ap.add_argument("--model_writeup_small", default="ollama/qwen3-16cpu")
ap.add_argument("--model_citation", default="ollama/qwen3-16cpu")
ap.add_argument("--model_review", default="ollama/qwen3-16cpu")
ap.add_argument("--skip_report", action="store_true", help="summaries already written")
ap.add_argument("--skip_plots", action="store_true", help="figures/ already exists")
ap.add_argument("--skip_writeup", action="store_true")
ap.add_argument("--skip_review", action="store_true")
args = ap.parse_args()

idea_dir = osp.abspath(args.idea_dir.rstrip("/"))
os.environ["AI_SCIENTIST_ROOT"] = os.getcwd()
sys.path.insert(0, os.getcwd())

from launch_scientist_bfts import find_pdf_path_for_review, save_token_tracker  # noqa: E402
from ai_scientist.llm import create_client  # noqa: E402
from ai_scientist.perform_plotting import aggregate_plots  # noqa: E402
from ai_scientist.perform_writeup import perform_writeup  # noqa: E402
from ai_scientist.perform_icbinb_writeup import (  # noqa: E402
    perform_writeup as perform_icbinb_writeup,
    gather_citations,
)
from ai_scientist.perform_llm_review import perform_review, load_paper  # noqa: E402
from ai_scientist.perform_vlm_review import perform_imgs_cap_ref_review  # noqa: E402

try:  # _MODELS_USED_PATCH
    from ai_scientist.model_names import record_models as _rec
    _rec(idea_dir, {"writeup": args.model_writeup, "writeup_small": args.model_writeup_small, "citations": args.model_citation,
                  "review": args.model_review, "plots": args.model_agg_plots})
except Exception as _e:
    print("models_used.json not written:", _e)
log_dirs = sorted(glob.glob(osp.join(idea_dir, "logs", "*-run")))
if not log_dirs:
    sys.exit(f"No logs/*-run folder under {idea_dir}")
log_dir = Path(log_dirs[-1])


def extract(obj):
    if hasattr(obj, "journals"):
        return obj.journals, getattr(obj, "cfg", None)
    if isinstance(obj, dict) and "journals" in obj:
        return obj["journals"], obj.get("cfg")
    if isinstance(obj, (list, tuple)):
        return dict(obj), None
    raise TypeError(f"unrecognized pickle content: {type(obj)}")


def load_state():
    cands = [log_dir / "manager.pkl"]
    cks = glob.glob(str(log_dir / "stage_*" / "checkpoint.pkl"))
    cks.sort(key=lambda p: int(Path(p).parent.name.split("_")[1]), reverse=True)
    cands += [Path(c) for c in cks]
    for c in cands:
        if not c.exists():
            continue
        try:
            with open(c, "rb") as f:
                journals, cfg = extract(pickle.load(f))
            print(f"Loaded journals from {c}: {list(journals.keys())}")
            return journals, cfg
        except Exception as e:
            print(f"  could not use {c}: {e!r}")
    sys.exit("No usable manager.pkl / checkpoint.pkl found")


if not args.skip_report:
    journals, cfg = load_state()
    if cfg is None:
        from omegaconf import OmegaConf
        cfg = OmegaConf.load(sorted(glob.glob(str(log_dir / "stage_*" / "config.yaml")))[0])
    from ai_scientist.treesearch.log_summarization import overall_summarize

    print("Generating final summaries from all stages...")
    draft, baseline, research, ablation = overall_summarize(journals.items(), cfg)
    for name, obj in [("draft", draft), ("baseline", baseline), ("research", research), ("ablation", ablation)]:
        with open(log_dir / f"{name}_summary.json", "w") as f:
            json.dump(obj, f, indent=2)
        print(f"  wrote {log_dir / (name + '_summary.json')}")

if not args.skip_plots:
    src = log_dir / "experiment_results"
    if src.exists():
        shutil.copytree(src, osp.join(idea_dir, "experiment_results"), dirs_exist_ok=True)
    aggregate_plots(base_folder=idea_dir, model=args.model_agg_plots)
    from ai_scientist.perform_plotting import check_final_script  # _PLOT_GUARD_PATCH
    check_final_script(idea_dir)
    shutil.rmtree(osp.join(idea_dir, "experiment_results"), ignore_errors=True)

save_token_tracker(idea_dir)

if not args.skip_writeup:
    writeup_success = False
    citations_text = gather_citations(
        idea_dir, num_cite_rounds=args.num_cite_rounds, small_model=args.model_citation
    )
    for attempt in range(args.writeup_retries):
        print(f"Writeup attempt {attempt+1} of {args.writeup_retries}")
        if args.writeup_type == "normal":
            writeup_success = perform_writeup(
                base_folder=idea_dir, small_model=args.model_writeup_small,
                big_model=args.model_writeup, page_limit=10, num_cite_rounds=args.num_cite_rounds,
            )
        else:
            writeup_success = perform_icbinb_writeup(
                base_folder=idea_dir, small_model=args.model_writeup_small,
                big_model=args.model_writeup, page_limit=10, citations_text=citations_text,
            )
        if writeup_success:
            break
    if not writeup_success:
        print("Writeup did not complete successfully after all retries.")

save_token_tracker(idea_dir)

if not args.skip_review and not args.skip_writeup:
    pdf_path = find_pdf_path_for_review(idea_dir)
    if pdf_path and osp.exists(pdf_path):
        print("Paper found at:", pdf_path)
        paper_content = load_paper(pdf_path)
        client, client_model = create_client(args.model_review)
        review_text = perform_review(paper_content, client_model, client)
        try:
            review_img_cap_ref = perform_imgs_cap_ref_review(client, client_model, pdf_path)
        except Exception as e:
            print(f"Image/caption review skipped ({e}); keeping the text review.")
            review_img_cap_ref = None
        with open(osp.join(idea_dir, "review_text.txt"), "w") as f:
            f.write(json.dumps(review_text, indent=4))
        with open(osp.join(idea_dir, "review_img_cap_ref.json"), "w") as f:
            json.dump(review_img_cap_ref, f, indent=4)
        print("Paper review completed.")
    else:
        print("No PDF found; review skipped.")

print("finish_run.py done. Output in", idea_dir)
