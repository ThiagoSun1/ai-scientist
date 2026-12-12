#!/usr/bin/env python3
"""Block fabricated data in the figure-making step. Idempotent. Backups: <file>.before_plotguard
    python patch_plot_guard.py /path/to/work/AI-Scientist-v2
1. perform_plotting.py: a plotting script that generates random values, uses words like simulate/synthetic/placeholder,
   or never loads a .npy file is REJECTED (not run); the model is told why and asked to rewrite it from real data.
2. The model cannot end the reflection loop ("I am done") while its script fails the check.
3. launch_scientist_bfts.py and finish_run.py stop with an error if no script passed the check (no silent fake figures).
4. The plotting prompt now states these rules.
"""
import pathlib, py_compile, re, shutil, sys

root = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
pp = root / "ai_scientist" / "perform_plotting.py"
GUARD = '''# _PLOT_GUARD_PATCH
_FAKE_PATTERNS = [
    (r"\\.(normal|randn|rand|randint|uniform|beta|binomial|poisson|gamma|exponential|lognormal|multivariate_normal|random_sample)\\s*\\(", "random number generator used to create values"),
    (r"(np|numpy)\\.random\\.random\\s*\\(|\\brng\\.random\\s*\\(|\\brandom\\.(gauss|uniform|random|randint)\\s*\\(", "random number generator used to create values"),
    (r"(np|numpy)\\.random\\.choice\\s*\\(\\s*\\[", "random choice from a hard-coded list of numbers"),
    (r"torch\\.(rand|randn|randint)", "random number generator used to create values"),
    (r"simulat|synthetic|dummy|placeholder|\\bfake\\b|\\bmock\\b|made[- ]up|for demonstration|illustrative data|would be loaded|if no actual", "wording that signals made-up data"),
]


def _fake_data_issues(code):
    import re as _re

    issues = []
    lines = code.splitlines()
    for pat, why in _FAKE_PATTERNS:
        m = _re.search(pat, code, flags=_re.I)
        if m:
            ln = code.count("\\n", 0, m.start()) + 1
            issues.append(f"line {ln}: {why}: {lines[ln - 1].strip()[:100]}")
    if "np.load" not in code and "numpy.load" not in code:
        issues.append("the script never loads a .npy file")
    return issues


def check_final_script(base_folder):
    """Stop the pipeline if no plotting script passed the data-integrity check."""
    import os as _os

    p = _os.path.join(base_folder, "auto_plot_aggregator.py")
    if not _os.path.exists(p):
        raise RuntimeError("No plotting script passed the data-integrity check, so no figures were made. Stopping instead of using fake figures.")
    issues = _fake_data_issues(open(p).read())
    if issues:
        raise RuntimeError("The final plotting script fails the data-integrity check: " + "; ".join(issues))


'''
REJECT = '''    _issues = _fake_data_issues(aggregator_code)  # _PLOT_GUARD_PATCH
    if _issues:
        print("[red]Plotting script REJECTED by the data-integrity check; it was not run.[/red]")
        return (
            "DATA-INTEGRITY CHECK FAILED - the script was NOT run. Problems found:\\n- " + "\\n- ".join(_issues)
            + "\\nRewrite the script so that EVERY plotted value comes from arrays loaded with np.load from the exact .npy paths "
            "in the summaries (or numbers copied from the JSON summaries). Do not generate random numbers, do not simulate or "
            "fabricate anything, and do not reuse one array in place of another. If a figure cannot be built from real saved data, "
            "leave that figure out."
        )
'''
OLD_RULE = "4) Do not hallucinate data. Data must either be loaded from .npy files or copied from the JSON summaries."
NEW_RULE = (OLD_RULE + " NEVER generate random numbers, simulate, add noise, or reuse one array in place of another. A script that uses "
            "random value generators, the words simulate/synthetic/placeholder/dummy, or has no np.load call is rejected and not run. "
            "If the real data for a figure is missing, omit that figure.")

t = pp.read_text()
if "_PLOT_GUARD_PATCH" in t:
    print("[skip] perform_plotting.py: already patched")
else:
    edits = [("def run_aggregator_script(", GUARD + "def run_aggregator_script("),
             ('    with open(aggregator_script_path, "w") as f:\n        f.write(aggregator_code)\n',
              REJECT + '    with open(aggregator_script_path, "w") as f:\n        f.write(aggregator_code)\n'),
             ('        if "I am done" in reflection_response:',
              '        if "I am done" in reflection_response and not _fake_data_issues(aggregator_code):'),
             (OLD_RULE, NEW_RULE)]
    for old, new in edits:
        if t.count(old) != 1:
            sys.exit(f"[FAIL] perform_plotting.py: anchor found {t.count(old)}x (expected 1): {old[:60]!r}; nothing changed")
        t = t.replace(old, new)
    try:
        compile(t, str(pp), "exec")
    except SyntaxError as e:
        sys.exit(f"[FAIL] perform_plotting.py would not compile ({e}); nothing changed")
    shutil.copy2(pp, pp.with_name(pp.name + ".before_plotguard"))
    pp.write_text(t)
    print("[ok]   perform_plotting.py: guard added (rejects fake-data scripts, blocks early 'I am done', prompt updated)")

call = re.compile(r"^(\s*)aggregate_plots\(base_folder=idea_dir, model=args\.model_agg_plots\)[ \t]*$", re.M)
for name in ("launch_scientist_bfts.py", "finish_run.py"):
    f = root / name
    if not f.exists():
        print(f"[skip] {name} not found")
        continue
    s = f.read_text()
    if "_PLOT_GUARD_PATCH" in s:
        print(f"[skip] {name}: already patched")
        continue
    ms = call.findall(s)
    if len(ms) != 1:
        print(f"[WARN] {name}: aggregate_plots call found {len(ms)}x; add check_final_script(idea_dir) after it by hand")
        continue
    s2 = call.sub(lambda m: m.group(0) + "\n" + m.group(1) + "from ai_scientist.perform_plotting import check_final_script  # _PLOT_GUARD_PATCH\n"
                  + m.group(1) + "check_final_script(idea_dir)", s)
    try:
        compile(s2, str(f), "exec")
    except SyntaxError as e:
        print(f"[WARN] {name}: would not compile ({e}); left unchanged")
        continue
    shutil.copy2(f, f.with_name(f.name + ".before_plotguard"))
    f.write_text(s2)
    print(f"[ok]   {name}: stops with an error if no plotting script passed the check")
for f in (pp, root / "launch_scientist_bfts.py", root / "finish_run.py"):
    if f.exists():
        py_compile.compile(str(f), doraise=True)
print("done; syntax OK")
