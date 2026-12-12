#!/usr/bin/env python3
"""Add resume support to AI-Scientist-v2.

Usage:  python patch_resume.py /path/to/work/AI-Scientist-v2
Then:   python launch_scientist_bfts.py --resume_dir experiments/<run_folder> [same flags as before]

How it works: AgentManager already writes logs/<exp>/stage_<name>/checkpoint.pkl
when each MAIN stage (1-4) finishes. This patch lets a new process load the newest
checkpoint, re-enter the same experiment folder, and start the NEXT main stage.
Progress inside a half-finished stage is not saved upstream, so it is redone.

Idempotent; writes <file>.before_resume backups on first run.
"""
import pathlib, shutil, sys, py_compile, re

root = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
am = root / "ai_scientist/treesearch/agent_manager.py"
pe = root / "ai_scientist/treesearch/perform_experiments_bfts_with_agentmanager.py"
ln = root / "launch_scientist_bfts.py"


def backup(p):
    b = p.with_name(p.name + ".before_resume")
    if not b.exists():
        shutil.copy2(p, b)


def sub_once(path, old, new, marker):
    t = path.read_text()
    if marker in t:
        print(f"[skip] {path.name}: {marker} already applied")
        return
    if t.count(old) != 1:
        sys.exit(f"[FAIL] {path.name}: anchor for {marker} found {t.count(old)}x (expected 1)")
    backup(path)
    path.write_text(t.replace(old, new))
    print(f"[ok]   {path.name}: {marker}")


# ---------------------------------------------------------- 1. AgentManager
method = '''    def resume_from_checkpoint(self, checkpoint):
        """_RESUME_PATCH: restore the state saved at the end of a main stage and
        advance to the next main stage, mirroring what run() does right after
        _save_checkpoint()."""
        ck = checkpoint
        self.journals = ck["journals"]
        self.stage_history = ck["stage_history"]
        last_name = list(self.journals.keys())[-1]
        main_num = int(last_name.split("_")[0])
        last_stage = Stage(
            name=last_name,
            description="resumed",
            goals=self.main_stage_goals[main_num],
            max_iterations=self._get_max_iterations(main_num),
            num_drafts=self.cfg.agent.search.num_drafts,
            stage_number=main_num,
        )
        self.current_stage_number = main_num
        self.completed_stages = list(self.journals.keys())
        nxt = self._create_next_main_stage(last_stage, self.journals[last_name])
        if nxt is None:
            raise RuntimeError("Checkpoint is from the final stage; nothing left to resume")
        self.stage_history.append(
            StageTransition(
                from_stage=last_name,
                to_stage=nxt.name,
                reason=f"Moving to {nxt.description} (resumed from checkpoint)",
                config_adjustments={},
            )
        )
        self.stages = [
            Stage(
                name=n,
                description="resumed",
                goals=self.main_stage_goals[int(n.split("_")[0])],
                max_iterations=self._get_max_iterations(int(n.split("_")[0])),
                num_drafts=self.cfg.agent.search.num_drafts,
                stage_number=int(n.split("_")[0]),
            )
            for n in self.journals.keys()
        ] + [nxt]
        self.journals[nxt.name] = Journal()
        self.current_stage = nxt
        print(f"[green]Resumed: finished through {last_name}; starting {nxt.name}[/green]")

'''
sub_once(am, "    def run(self, exec_callback, step_callback=None):",
         method + "    def run(self, exec_callback, step_callback=None):", "_RESUME_PATCH")

# ------------------------------------------------- 2. perform_experiments
sub_once(
    pe,
    "def perform_experiments_bfts(config_path: str):",
    "def perform_experiments_bfts(config_path: str, resume_checkpoint=None):",
    "resume_checkpoint=None",
)
sub_once(
    pe,
    "    cfg = load_cfg(config_path)\n",
    '''    cfg = load_cfg(config_path)
    _resume_ck = None
    if resume_checkpoint:  # _RESUME_CFG_PATCH: re-enter the original run folders
        with open(resume_checkpoint, "rb") as _f:
            _resume_ck = pickle.load(_f)
        _old = _resume_ck["cfg"]
        cfg.exp_name = _old.exp_name
        cfg.log_dir = Path(_old.log_dir)
        cfg.workspace_dir = Path(_old.workspace_dir)
''',
    "_RESUME_CFG_PATCH",
)
sub_once(
    pe,
    "    prog = Progress(\n",
    "    if _resume_ck is not None:  # _RESUME_MGR_PATCH\n"
    "        manager.resume_from_checkpoint(_resume_ck)\n\n"
    "    prog = Progress(\n",
    "_RESUME_MGR_PATCH",
)

# ------------------------------------------------------------ 3. launcher
t = ln.read_text()
if "--resume_dir" in t:
    print("[skip] launch_scientist_bfts.py: already applied")
else:
    start = "    date = datetime.now().strftime"
    end = "    perform_experiments_bfts(idea_config_path)\n"
    i, j = t.index(start), t.index(end) + len(end)
    block = t[i:j]
    if '"""' in block or "'''" in block:
        sys.exit("[FAIL] launcher block contains triple quotes; refusing to re-indent")
    indented = "".join(("    " + l if l.strip() else l) for l in block.splitlines(True))
    resume_branch = '''    else:
        import glob
        idea_dir = args.resume_dir.rstrip("/")
        _cks = glob.glob(osp.join(idea_dir, "logs", "*", "stage_*", "checkpoint.pkl"))
        if not _cks:
            sys.exit(f"No checkpoint.pkl found under {idea_dir}/logs - nothing to resume. "
                     "(A checkpoint is written only when a whole main stage finishes.)")
        _ck = max(_cks, key=lambda p: int(osp.basename(osp.dirname(p)).split("_")[1]))
        print(f"Resuming {idea_dir} from {_ck}")
        perform_experiments_bfts(osp.join(idea_dir, "bfts_config.yaml"), resume_checkpoint=_ck)
'''
    new_block = "    if not args.resume_dir:\n" + indented + resume_branch
    t = t[:i] + new_block + t[j:]
    anchor = '    return parser.parse_args()\n'
    arg = '''    parser.add_argument(
        "--resume_dir",
        type=str,
        default=None,
        help="Existing experiments/<run> folder; resume at the next unfinished main stage",
    )
'''
    assert t.count(anchor) == 1
    t = t.replace(anchor, arg + anchor)
    backup(ln)
    ln.write_text(t)
    print("[ok]   launch_scientist_bfts.py: --resume_dir")

for f in (am, pe, ln):
    py_compile.compile(str(f), doraise=True)
print("done; syntax OK")
