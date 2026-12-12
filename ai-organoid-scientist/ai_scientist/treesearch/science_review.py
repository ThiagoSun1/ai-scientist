"""Science reviewer for the experiment stages (goes into ai_scientist/treesearch/science_review.py).

When a stage (or sub-stage) looks finished, an independent reviewer model reads the stage's best attempt (plan, code,
printed output, metrics, figure notes) and checks it against a fixed checklist (controls, comparable groups, unit of
analysis, valid statistics, no simulated numbers, claims supported by output).
  pass   -> the stage finishes as before
  revise -> the stage keeps going; the required fixes are added to the feedback the next attempts see
            (shown in the tree under 'Execution Time Feedback'), with a small extra budget so it cannot loop forever.
Every review is appended to logs/0-run/science_reviews.jsonl; problems still open when the budget runs out go to
logs/0-run/science_review_unresolved.md.

Settings: <repo>/science_review.json (all optional), e.g.
  {"enabled": true, "model": "ollama/ais-review", "temp": 0.3, "max_extra_attempts": 3, "stages": [1, 2, 3, 4],
   "extra_checklist": ["Organoid hepatocyte-like cells must be compared with tissue hepatocytes, not all epithelial cells"]}
Switch off for one run with:  export AIS_SCIENCE_REVIEW=0
If the reviewer call fails, the stage is NOT blocked (the failure is logged).
"""
import datetime, json, os
from pathlib import Path

DEFAULTS = {"enabled": True, "model": "ollama/ais-review", "temp": 0.3, "max_extra_attempts": 3, "stages": [1, 2, 3, 4],
            "extra_checklist": []}

CHECKLIST = [
    "Real data only: every reported number is printed by the code from the real input files; nothing simulated, random "
    "(np.random etc.), hard-coded or copied from the task text.",
    "Negative control / null baseline: the main score is compared with what chance gives (e.g. shuffled labels or genes, "
    "an unrelated group), so a reader can tell whether the value is meaningful.",
    "Upper bound / positive control where possible (e.g. comparing two halves of the reference data with each other).",
    "Like is compared with like: the groups being compared are the same kind of thing (same cell type, same condition); "
    "the labels used to select them are stated.",
    "Unit of analysis: results are shown per study / per donor / per batch (or held out by study), not only on pooled data "
    "where batch or protocol differences can drive the result.",
    "Valid statistics: uncertainty is estimated over independent units (donors, studies, cells), not over items that share "
    "information (e.g. gene pairs); multiple comparisons handled; thresholds fixed in advance or swept and reported.",
    "Conclusions in the plan / analysis follow from the printed numbers; no claim about an analysis that was not run.",
]

STAGE_EXPECT = {
    1: "Stage 1 (initial implementation): a correct, working baseline on the real data with the right groups selected. "
       "Controls may still be missing, but must not be faked.",
    2: "Stage 2 (baseline tuning): the baseline is tuned; choices such as thresholds are justified or swept. "
       "A null baseline should exist by the end of this stage.",
    3: "Stage 3 (main research): the main analyses including null baseline, upper bound and per-study/per-donor results.",
    4: "Stage 4 (ablations): robustness / ablation results on the real data, each compared with the same controls.",
}

SPEC_SCHEMA = {
    "type": "object",
    "properties": {
        "verdict": {"type": "string", "enum": ["pass", "revise"],
                    "description": "pass = acceptable for this stage; revise = must be fixed before the stage can finish"},
        "score": {"type": "integer", "description": "scientific quality for this stage, 1 (unusable) to 10 (excellent)"},
        "problems": {"type": "array", "items": {"type": "string"}, "description": "concrete problems found, citing the code or output"},
        "required_fixes": {"type": "array", "items": {"type": "string"},
                           "description": "specific changes the next attempt must make (empty if pass)"},
        "reasoning": {"type": "string", "description": "short justification"},
    },
    "required": ["verdict", "score", "problems", "required_fixes", "reasoning"],
}


def settings():
    s = dict(DEFAULTS)
    p = Path(__file__).resolve().parents[2] / "science_review.json"
    try:
        if p.exists():
            s.update(json.load(open(p)))
    except Exception as e:
        print(f"science_review.json not read: {e}")
    if os.environ.get("AIS_SCIENCE_REVIEW", "").strip() in ("0", "false", "no", "off"):
        s["enabled"] = False
    return s


def _cut(x, n):
    x = "" if x is None else str(x)
    return x if len(x) <= n else x[: n // 2] + f"\n...[{len(x) - n} characters cut]...\n" + x[-n // 2:]


def _node_text(n):
    term = getattr(n, "_term_out", None)
    term = "".join(term) if isinstance(term, list) else (term or "")
    metric = getattr(getattr(n, "metric", None), "value", None)
    return (f"PLAN:\n{_cut(getattr(n, 'plan', ''), 4000)}\n\nCODE:\n{_cut(getattr(n, 'code', ''), 14000)}\n\n"
            f"PRINTED OUTPUT:\n{_cut(term, 8000)}\n\nMETRICS:\n{_cut(json.dumps(metric, default=str), 3000)}\n\n"
            f"ANALYSIS BY THE PIPELINE:\n{_cut(getattr(n, 'analysis', ''), 2000)}\n\n"
            f"FIGURE NOTES:\n{_cut(getattr(n, 'vlm_feedback_summary', ''), 2000)}\n{_cut(getattr(n, 'plot_analyses', ''), 3000)}\n\n"
            f"PLOTTING CODE:\n{_cut(getattr(n, 'plot_code', ''), 5000)}")


def _log_dir(mgr):
    w = Path(mgr.workspace_dir)
    d = w.parent / "logs" / w.name
    d.mkdir(parents=True, exist_ok=True)
    return d


def review_node(mgr, stage, node, s, query, FunctionSpec):
    checklist = CHECKLIST + list(s.get("extra_checklist") or [])
    try:
        idea = mgr._curate_task_desc(stage)
    except Exception:
        idea = ""
    prompt = ("You are a strict but fair scientific reviewer checking ONE experiment step of an automated research "
              "pipeline BEFORE it is allowed to move on. Judge the science, not the coding style.\n\n"
              f"RESEARCH TASK:\n{_cut(idea, 5000)}\n\nCURRENT STAGE: {stage.name}\nSTAGE GOALS: {_cut(stage.goals, 2000)}\n"
              f"WHAT IS EXPECTED AT THIS STAGE: {STAGE_EXPECT.get(stage.stage_number, '')}\n\n"
              "CHECKLIST (apply what is reasonable for this stage; anything faked is always 'revise'):\n"
              + "\n".join(f"{i + 1}. {c}" for i, c in enumerate(checklist))
              + "\n\nTHE ATTEMPT TO REVIEW:\n" + _node_text(node)
              + "\n\nAnswer with verdict 'pass' or 'revise'. For 'revise', give required_fixes the next attempt can carry out "
                "with the same data files (no new downloads). Do not ask for things that are impossible with the data.")
    out = query(system_message=prompt, user_message=None,
                func_spec=FunctionSpec(name="science_review", json_schema=SPEC_SCHEMA,
                                       description="Scientific review of one experiment step"),
                model=s["model"], temperature=s["temp"])
    if not isinstance(out, dict) or out.get("verdict") not in ("pass", "revise"):
        raise ValueError(f"unexpected reviewer reply: {str(out)[:300]}")
    return out


def install(AgentManager, query, FunctionSpec):
    if getattr(AgentManager, "_science_review_installed", False):
        return
    orig = AgentManager._check_stage_completion

    def gate(self, stage, result):
        complete, fb = result if isinstance(result, tuple) else (result, "")
        if not complete:
            return result
        s = settings()
        if not s["enabled"] or stage.stage_number not in s["stages"]:
            return result
        journal = self.journals[stage.name]
        try:
            node = self._get_best_implementation(stage.name)
        except Exception:
            node = None
        if node is None:
            return result
        st = self.__dict__.setdefault("_sr_state", {}).setdefault(stage.name, {"passed": [], "failed": [], "n0": None, "last": None})
        nid = str(getattr(node, "id", id(node)))
        if nid in st["passed"]:
            return result
        logd = _log_dir(self)
        used = 0 if st["n0"] is None else len(journal.nodes) - st["n0"]
        out_of_budget = st["n0"] is not None and used >= s["max_extra_attempts"]

        def close(last):
            if st.get("closed") is None:
                st["closed"] = nid
                with open(logd / "science_review_unresolved.md", "a") as f:
                    f.write(f"## {stage.name} (budget of {s['max_extra_attempts']} extra attempts used)\n"
                            + "\n".join(f"- {x}" for x in (last or {}).get("required_fixes", [])) + "\n\n")
                print(f"[yellow]Science review: extra budget used for {stage.name}; moving on, open problems logged[/yellow]")
            return result

        if nid in st["failed"]:
            return close(st["last"]) if out_of_budget else (False, "Science review: waiting for a new best attempt that addresses the required fixes")
        print(f"[cyan]Science review of {stage.name} (node {nid[:8]}) by {s['model']}...[/cyan]")
        try:
            rev = review_node(self, stage, node, s, query, FunctionSpec)
        except Exception as e:
            print(f"[red]Science review failed ({e}); stage not blocked[/red]")
            rev = None
        rec = {"when": datetime.datetime.now().strftime("%Y-%m-%d %H:%M"), "stage": stage.name, "node": nid,
               "model": s["model"], "review": rev, "extra_attempts_used": used}
        with open(logd / "science_reviews.jsonl", "a") as f:
            f.write(json.dumps(rec, default=str) + "\n")
        if rev is None or rev["verdict"] == "pass":
            st["passed"].append(nid)
            if rev:
                print(f"[green]Science review PASSED {stage.name} (score {rev.get('score')})[/green]")
                node.exec_time_feedback = ((getattr(node, "exec_time_feedback", "") or "") +
                                           f"\nSCIENCE REVIEW ({s['model']}): pass, score {rev.get('score')}. {rev.get('reasoning', '')}").strip()
            return result
        st["failed"].append(nid); st["last"] = rev
        if out_of_budget:
            node.exec_time_feedback = ((getattr(node, "exec_time_feedback", "") or "") +
                                       f"\nSCIENCE REVIEW ({s['model']}): still 'revise' (score {rev.get('score')}) after the extra attempts; open problems logged.").strip()
            return close(rev)
        if st["n0"] is None:
            st["n0"] = len(journal.nodes)
        remaining = s["max_extra_attempts"] - (len(journal.nodes) - st["n0"])
        stage.max_iterations = max(stage.max_iterations, len(journal.nodes) + remaining)
        fixes = "\n".join(f"- {x}" for x in rev.get("required_fixes") or rev.get("problems") or [])
        msg = (f"SCIENCE REVIEW ({s['model']}, score {rev.get('score')}): this stage cannot finish yet. "
               f"The next attempt MUST make these changes (same data files, real numbers only):\n{fixes}")
        node.exec_time_feedback = ((getattr(node, "exec_time_feedback", "") or "") + "\n" + msg).strip()
        print(f"[yellow]Science review REVISE {stage.name} (score {rev.get('score')}); {remaining} extra attempt(s) allowed[/yellow]\n{fixes}")
        return (False, msg)

    def wrapped(self, stage):
        return gate(self, stage, orig(self, stage))

    AgentManager._check_stage_completion = wrapped
    AgentManager._science_review_installed = True

    if hasattr(AgentManager, "_check_substage_completion"):
        orig_sub = AgentManager._check_substage_completion

        def wrapped_sub(self, current_substage, journal):
            return gate(self, current_substage, orig_sub(self, current_substage, journal))

        AgentManager._check_substage_completion = wrapped_sub
