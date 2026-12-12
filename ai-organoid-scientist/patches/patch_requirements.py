#!/usr/bin/env python3
"""Make every experiment step (and the science reviewer) see <repo>/experiment_requirements.md. Idempotent.
    python patch_requirements.py /path/to/work/AI-Scientist-v2      (experiment_requirements.md must be next to this script)
1. copies experiment_requirements.md to the repo root (an existing different copy is kept as .old)
2. agent_manager.py: the task text given to the coder in every stage ends with the requirements
   (the science reviewer reads the same task text). Backup: agent_manager.py.before_requirements
3. science_review.json: adds a checklist line "the MANDATORY ANALYSIS REQUIREMENTS are met"
Remove or rename experiment_requirements.md to switch it off.
"""
import json, pathlib, py_compile, shutil, sys

root = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
here = pathlib.Path(__file__).resolve().parent
src, dst = here / "experiment_requirements.md", root / "experiment_requirements.md"
if src.resolve() != dst.resolve():
    if not src.exists():
        sys.exit("[FAIL] experiment_requirements.md not found next to this script; nothing changed")
    if dst.exists() and dst.read_text() != src.read_text():
        shutil.copy2(dst, dst.with_suffix(".md.old")); print("[note] previous experiment_requirements.md kept as .md.old")
    if not dst.exists() or dst.read_text() != src.read_text():
        shutil.copy2(src, dst); print("[edit] experiment_requirements.md installed")
    else:
        print("[ok-already] experiment_requirements.md")

p = root / "ai_scientist" / "treesearch" / "agent_manager.py"; t = p.read_text()
if "_REQUIREMENTS_PATCH" in t:
    print("[ok-already] agent_manager.py")
elif "class AgentManager" not in t or "def _get_task_desc_str" not in t:
    sys.exit("[FAIL] agent_manager.py: AgentManager._get_task_desc_str not found; not changed")
else:
    b = p.with_name(p.name + ".before_requirements")
    if not b.exists():
        shutil.copy2(p, b)
    t = t.rstrip("\n") + '''


# _REQUIREMENTS_PATCH: append <repo>/experiment_requirements.md to the task text of every stage
def _req_wrap(_f):
    def _g(self):
        s = _f(self)
        try:
            _p = Path(__file__).resolve().parents[2] / "experiment_requirements.md"
            if _p.exists():
                s += ("\\n\\nMANDATORY ANALYSIS REQUIREMENTS (set by the human researcher; they override anything above "
                      "that conflicts with them):\\n" + _p.read_text() + "\\n")
        except Exception as _e:
            print("experiment requirements not added:", _e)
        return s
    return _g


AgentManager._get_task_desc_str = _req_wrap(AgentManager._get_task_desc_str)
'''
    p.write_text(t); py_compile.compile(str(p), doraise=True); print("[edit] agent_manager.py: requirements added to every stage's task text")

cfg = root / "science_review.json"
line = "The MANDATORY ANALYSIS REQUIREMENTS at the end of the research task are met, as far as is reasonable for this stage."
if cfg.exists():
    s = json.load(open(cfg)); ex = s.setdefault("extra_checklist", [])
    if line in ex:
        print("[ok-already] science_review.json checklist")
    else:
        ex.insert(0, line); json.dump(s, open(cfg, "w"), indent=1); print("[edit] science_review.json: checklist line added")
else:
    print("[skip] science_review.json not found (run patch_science_review.py first)")
print("done")
