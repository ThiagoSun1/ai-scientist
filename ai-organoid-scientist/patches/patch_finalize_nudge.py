import pathlib, py_compile, re, shutil, sys
root = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
p = root / "ai_scientist" / "perform_ideation_temp_free.py"; t = p.read_text()
if "_FINALIZE_NUDGE" in t: print("[ok-already] ideation finalize nudge")
else:
    m = re.search(r'(?m)^([ \t]*)last_tool_results=last_tool_results or "No new results\.",\n([ \t]*)\)\n', t)
    if not m: sys.exit("[FAIL] reflection prompt anchor not found; not changed")
    ind = m.group(2)
    add = (f'{ind}if reflection_round == num_reflections - 1:  # _FINALIZE_NUDGE\n'
           f'{ind}    prompt_text += ("\\n\\nTHIS IS THE LAST ROUND. Do not search again. You MUST answer with ACTION: FinalizeIdea "\n'
           f'{ind}                    "and the complete idea JSON now, otherwise the idea is lost.")\n'
           f'{ind}else:\n'
           f'{ind}    prompt_text += ("\\n\\nWhen the idea is solid and checked against the literature, finalize it with ACTION: "\n'
           f'{ind}                    "FinalizeIdea; you do not need to use every round. Round " + str(reflection_round + 1) + " of " + str(num_reflections) + ".")\n')
    b = p.with_name(p.name + ".before_nudge")
    if not b.exists(): shutil.copy2(p, b)
    t = t[:m.end()] + add + t[m.end():]
    p.write_text(t); py_compile.compile(str(p), doraise=True); print("[edit] ideation: the last round must finalize the idea")
