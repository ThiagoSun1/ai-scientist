import pathlib, py_compile, shutil, sys
p = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "ai_scientist/treesearch/agent_manager.py"); t = p.read_text()
if "_IDEA_KEYS_PATCH" in t: print("[ok-already] agent_manager.py accepts underscore idea keys"); sys.exit(0)
if "class AgentManager" not in t: sys.exit("[FAIL] AgentManager not found; not changed")
b = p.with_name(p.name + ".before_ideakeys")
if not b.exists(): shutil.copy2(p, b)
t = t.rstrip("\n") + '''


# _IDEA_KEYS_PATCH: ideas written with underscores (Short_Hypothesis) also get the spaced names the code expects
_orig_am_init = AgentManager.__init__


def _am_init(self, *args, **kwargs):
    def fix(td):
        try:
            d = json.loads(td)
            for k in list(d):
                if "_" in k and k.replace("_", " ") not in d:
                    d[k.replace("_", " ")] = d[k]
            return json.dumps(d)
        except Exception:
            return td
    if "task_desc" in kwargs:
        kwargs["task_desc"] = fix(kwargs["task_desc"])
    elif args:
        args = (fix(args[0]),) + tuple(args[1:])
    return _orig_am_init(self, *args, **kwargs)


AgentManager.__init__ = _am_init
'''
p.write_text(t); py_compile.compile(str(p), doraise=True); print("[edit] agent_manager.py: underscore idea keys accepted from now on")
