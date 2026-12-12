#!/usr/bin/env python3
"""ONE-FILE FIX BUNDLE for AI-Scientist-v2 (Ollama / Qwen3 setup).

Usage:   python apply_all_fixes.py /path/to/work/AI-Scientist-v2
Safe to run repeatedly: every fix has a marker and is skipped if already applied.
Backups: <file>.before_allfixes (created once per file).
"""
import pathlib, shutil, sys

root = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
BE = root / "ai_scientist/treesearch/backend/backend_openai.py"
PA = root / "ai_scientist/treesearch/parallel_agent.py"
LS = root / "ai_scientist/treesearch/log_summarization.py"
CF = root / "bfts_config.yaml"
failed = []


def edit(path, marker, pairs, label):
    """pairs: list of (old, new, expected_count). All-or-nothing per fix."""
    if not path.exists():
        failed.append(f"{label}: {path} missing")
        print(f"[FAIL] {label}: {path} missing")
        return
    t = path.read_text()
    if marker in t:
        print(f"[skip] {label}: already applied")
        return
    for old, new, n in pairs:
        if t.count(old) != n:
            failed.append(f"{label}: anchor found {t.count(old)}x, expected {n}: {old[:60]!r}")
            print(f"[FAIL] {label}: anchor found {t.count(old)}x (expected {n}); NOT applied")
            return
        t = t.replace(old, new)
    try:
        compile(t, str(path), "exec") if path.suffix == ".py" else None
    except SyntaxError as e:
        failed.append(f"{label}: would not compile ({e})")
        print(f"[FAIL] {label}: result would not compile ({e}); NOT applied")
        return
    bak = path.with_name(path.name + ".before_allfixes")
    if not bak.exists():
        shutil.copy2(path, bak)
    path.write_text(t)
    print(f"[ok]   {label}")


# ============================================================ 1. TOOLCALL
old = '''    t0 = time.time()
    completion = backoff_create(
        client.chat.completions.create,
        OPENAI_TIMEOUT_EXCEPTIONS,
        messages=messages,
        **filtered_kwargs,
    )
    req_time = time.time() - t0

    choice = completion.choices[0]

    if func_spec is None:
        output = choice.message.content
    else:
        assert (
            choice.message.tool_calls
        ), f"function_call is empty, it is not a function call: {choice.message}"
'''
new = '''    t0 = time.time()
    # _TOOLCALL_RETRY_PATCH: Ollama ignores tool_choice, so Qwen3 sometimes
    # answers in prose/reasoning with no tool call. Retry, then salvage JSON.
    _attempts = 4 if func_spec is not None else 1
    for _attempt in range(_attempts):
        completion = backoff_create(
            client.chat.completions.create,
            OPENAI_TIMEOUT_EXCEPTIONS,
            messages=messages,
            **filtered_kwargs,
        )
        choice = completion.choices[0]
        if func_spec is None or choice.message.tool_calls:
            break
        if _salvage_json(choice.message, func_spec) is not None:
            break
        print(f"[yellow]No tool call from model (attempt {_attempt + 1}/{_attempts}), retrying...[/yellow]")
    req_time = time.time() - t0

    if func_spec is None:
        output = choice.message.content
    elif not choice.message.tool_calls:
        output = _salvage_json(choice.message, func_spec)
        assert (
            output is not None
        ), f"function_call is empty, it is not a function call: {choice.message}"
        print("[yellow]Recovered function args from message text[/yellow]")
    else:
'''
tail = '''        assert (
            choice.message.tool_calls[0].function.name == func_spec.name
        ), "Function name mismatch"
'''
helper = '''

def _salvage_json(message, func_spec):
    """Find a JSON object containing all required keys in content/reasoning."""
    required = set(func_spec.json_schema.get("required", []))
    for text in (getattr(message, "content", None), getattr(message, "reasoning", None)):
        if not text:
            continue
        start = text.find("{")
        while start != -1:
            depth, in_str, esc = 0, False, False
            for i in range(start, len(text)):
                ch = text[i]
                if in_str:
                    if esc:
                        esc = False
                    elif ch == "\\\\":
                        esc = True
                    elif ch == '"':
                        in_str = False
                elif ch == '"':
                    in_str = True
                elif ch == "{":
                    depth += 1
                elif ch == "}":
                    depth -= 1
                    if depth == 0:
                        try:
                            obj = json.loads(text[start : i + 1])
                            if isinstance(obj, dict) and required <= set(obj):
                                return obj
                        except json.JSONDecodeError:
                            pass
                        break
            start = text.find("{", start + 1)
    return None

'''
edit(BE, "_TOOLCALL_RETRY_PATCH",
     [(old + tail, new + tail, 1), ("\ndef query(", helper + "\ndef query(", 1)],
     "1 TOOLCALL")

# ============================================================ 2. USER_ROLE
edit(BE, "_USER_ROLE_PATCH", [(
    "    messages = opt_messages_to_list(system_message, user_message)\n",
    '''    messages = opt_messages_to_list(system_message, user_message)
    # _USER_ROLE_PATCH: AI-Scientist sends every prompt as a lone system message.
    # Qwen3 chat templates then often stop after ~3 tokens (junk like '.org').
    # Send it as a user turn instead for Ollama models.
    if str(model_kwargs.get("model", "")).startswith("ollama/") and system_message and not user_message:
        messages = [{"role": "user", "content": system_message}]
''', 1)], "2 USER_ROLE")

# ============================================================ 3. REVIEW fallback
edit(PA, "_REVIEW_FALLBACK_PATCH", [(
    '''        response = cast(
            dict,
            query(
                system_message=prompt,
                user_message=None,
                func_spec=review_func_spec,
                model=self.cfg.agent.feedback.model,
                temperature=self.cfg.agent.feedback.temp,
            ),
        )

        node.analysis = response["summary"]''',
    '''        # _REVIEW_FALLBACK_PATCH: never let a flaky review call crash the worker
        try:
            response = cast(
                dict,
                query(
                    system_message=prompt,
                    user_message=None,
                    func_spec=review_func_spec,
                    model=self.cfg.agent.feedback.model,
                    temperature=self.cfg.agent.feedback.temp,
                ),
            )
        except Exception as _e:
            logger.error(f"Review query failed ({_e!r}); using heuristic review")
            _crashed = node.exc_type is not None
            response = {
                "is_bug": _crashed,
                "summary": (
                    f"Automatic review unavailable. Execution raised {node.exc_type}; fix the error."
                    if _crashed
                    else "Automatic review unavailable; execution finished without an exception."
                ),
            }

        node.analysis = response["summary"]''', 1)], "3 REVIEW")

# ============================================================ 4. SOFTFAIL
edit(PA, "_SOFTFAIL_PATCH", [(
    '''                traceback.print_exc()
                raise
            finally:''',
    '''                traceback.print_exc()
                # _SOFTFAIL_PATCH: skip this node; abort only on repeated failures
                self._consec_node_failures = getattr(self, "_consec_node_failures", 0) + 1
                if self._consec_node_failures >= 6:
                    raise
            else:
                self._consec_node_failures = 0
            finally:''', 1)], "4 SOFTFAIL")

# ============================================================ 5. EXTRACT
import re
t_pa = PA.read_text() if PA.exists() else ""
ret_pat = re.compile(r'        return "", completion_text(  # type: ignore)?\n')
stub = (
    '        return (\n'
    '            "No usable code was generated by the model.",\n'
    '            "raise RuntimeError(\'model produced no usable code; fix and rewrite the full script\')\\n",\n'
    '        )\n'
)
if "_EXTRACT_FIX_PATCH" in t_pa:
    print("[skip] 5 EXTRACT: already applied")
elif t_pa.count("def plan_and_code_query(self, prompt, retries=3)") != 2 or len(ret_pat.findall(t_pa)) != 2:
    failed.append("5 EXTRACT: anchors not found twice")
    print("[FAIL] 5 EXTRACT: anchors not found twice; NOT applied")
else:
    new_pa = t_pa.replace("def plan_and_code_query(self, prompt, retries=3)", "def plan_and_code_query(self, prompt, retries=5)")
    pairs = [
        ("            code = extract_code(completion_text)\n            nl_text = extract_text_up_to_code(completion_text)\n",
         '''            completion_text = completion_text or ""  # _EXTRACT_FIX_PATCH (None -> "")
            code = extract_code(completion_text)
            nl_text = extract_text_up_to_code(completion_text)
            if not code:
                print(
                    f"[extraction debug] reply chars={len(completion_text)} "
                    f"has_fence={'```' in completion_text} head={completion_text[:200]!r}"
                )
''', 2),
        ("            if code and nl_text:\n", "            if code:\n", 2),
        ("                return nl_text, code\n",
         '                return (nl_text or "Implementation (model gave no separate plan)."), code\n', 2),
    ]
    ok = True
    for o, n, c in pairs:
        if new_pa.count(o) != c:
            ok = False
            failed.append(f"5 EXTRACT: anchor found {new_pa.count(o)}x expected {c}: {o[:50]!r}")
            print(f"[FAIL] 5 EXTRACT: anchor found {new_pa.count(o)}x expected {c}; NOT applied")
            break
        new_pa = new_pa.replace(o, n)
    if ok:
        new_pa = ret_pat.sub(lambda m: stub, new_pa)
        try:
            compile(new_pa, str(PA), "exec")
        except SyntaxError as e:
            failed.append(f"5 EXTRACT: would not compile ({e})")
            print(f"[FAIL] 5 EXTRACT: would not compile ({e}); NOT applied")
        else:
            bak = PA.with_name(PA.name + ".before_allfixes")
            if not bak.exists():
                shutil.copy2(PA, bak)
            PA.write_text(new_pa)
            print("[ok]   5 EXTRACT")

# ============================================================ 6. SUMMARIZE
edit(LS, "_SUMMARIZE_FIX_PATCH", [
    ('''        stage_name, journal = stage_tuple
        annotate_history(journal, cfg=cfg)
        if idx in [1, 2]:''',
     '''        stage_name, journal = stage_tuple
        # _SUMMARIZE_FIX_PATCH: derive the main-stage index from the name
        # ("4_ablation_..._2_x" -> 3) instead of trusting list position.
        idx = int(stage_name.split("_")[0]) - 1
        annotate_history(journal, cfg=cfg)
        if idx in [1, 2]:''', 1),
    ('''        draft_summary, baseline_summary, research_summary, ablation_summary = results

    return draft_summary, baseline_summary, research_summary, ablation_summary
''',
     '''        _names = [n for n, _ in list(journals)]

    by_main = {}
    for _n, _res in zip(_names, results):
        by_main.setdefault(int(_n.split("_")[0]) - 1, []).append(_res)

    def _last(i):
        vals = [v for v in by_main.get(i, []) if v is not None]
        return vals[-1] if vals else None

    draft_summary = _last(0)
    baseline_summary = _last(1)
    research_summary = _last(2)
    ablation_summary = [
        x for v in by_main.get(3, []) if v for x in (v if isinstance(v, list) else [v])
    ]

    return draft_summary, baseline_summary, research_summary, ablation_summary
''', 1)], "6 SUMMARIZE")

# ============================================================ 7. CONFIG
if CF.exists():
    c = CF.read_text()
    a = "  code:\n    model: ollama/qwen3-coder-16cpu\n    temp: 1.0\n"
    b = "  code:\n    model: ollama/qwen3-coder-16cpu\n    temp: 0.7\n"
    if b in c:
        print("[skip] 7 CONFIG: already 0.7")
    elif a in c:
        bak = CF.with_name(CF.name + ".before_allfixes")
        if not bak.exists():
            shutil.copy2(CF, bak)
        CF.write_text(c.replace(a, b))
        print("[ok]   7 CONFIG: coder temp 0.7")
    else:
        failed.append("7 CONFIG: code block not found")
        print("[FAIL] 7 CONFIG: could not find the code: block (edit temp by hand)")

print()
if failed:
    print("SOME FIXES DID NOT APPLY:")
    for f in failed:
        print("  -", f)
    sys.exit(1)
print("All fixes present.")
