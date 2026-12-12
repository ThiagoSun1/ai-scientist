#!/usr/bin/env python3
"""Fix: 'AssertionError: function_call is empty' with Ollama/Qwen3.

Usage:  python patch_toolcall_fix.py /path/to/work/AI-Scientist-v2
Idempotent; writes <file>.before_toolcall_fix backups on first run.

1. backend_openai.py : retry when the model skips the tool call, then fall
   back to parsing a JSON object out of content/reasoning, then raise.
2. parallel_agent.py parse_exec_result : if the review query still fails,
   fall back to a heuristic review (buggy iff the node raised) instead of
   crashing the worker.
3. parallel_agent.py step : one failed worker no longer kills the whole run;
   abort only after 6 consecutive failed nodes.
"""
import pathlib, shutil, sys

root = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
be = root / "ai_scientist/treesearch/backend/backend_openai.py"
pa = root / "ai_scientist/treesearch/parallel_agent.py"


def patch(path, old, new, marker):
    t = path.read_text()
    if marker in t:
        print(f"[skip] {path.name}: {marker} already applied")
        return
    if t.count(old) != 1:
        sys.exit(f"[FAIL] {path.name}: anchor for {marker} found {t.count(old)}x (expected 1)")
    bak = path.with_name(path.name + ".before_toolcall_fix")
    if not bak.exists():
        shutil.copy2(path, bak)
    path.write_text(t.replace(old, new))
    print(f"[ok]   {path.name}: {marker}")


# ---------------------------------------------------------------- 1. backend
old1 = '''    t0 = time.time()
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
new1 = '''    t0 = time.time()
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
assert_tail_old = '''        assert (
            choice.message.tool_calls[0].function.name == func_spec.name
        ), "Function name mismatch"
        try:
            print(f"[cyan]Raw func call response: {choice}[/cyan]")
            output = json.loads(choice.message.tool_calls[0].function.arguments)
        except json.JSONDecodeError as e:
            logger.error(
                f"Error decoding the function arguments: {choice.message.tool_calls[0].function.arguments}"
            )
            raise e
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
t = be.read_text()
if "_TOOLCALL_RETRY_PATCH" not in t:
    # re-indent the original tail under the new 'else:' (it already sits at 8 spaces)
    patch(be, old1 + assert_tail_old, new1 + assert_tail_old, "_TOOLCALL_RETRY_PATCH")
    t = be.read_text()
    t = t.replace("\ndef query(", helper + "\ndef query(", 1)
    be.write_text(t)

# ------------------------------------------------- 2. review fallback
old2 = '''        response = cast(
            dict,
            query(
                system_message=prompt,
                user_message=None,
                func_spec=review_func_spec,
                model=self.cfg.agent.feedback.model,
                temperature=self.cfg.agent.feedback.temp,
            ),
        )

        node.analysis = response["summary"]'''
new2 = '''        # _REVIEW_FALLBACK_PATCH: never let a flaky review call crash the worker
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

        node.analysis = response["summary"]'''
patch(pa, old2, new2, "_REVIEW_FALLBACK_PATCH")

# ------------------------------------------------- 3. soft-fail in step()
old3 = '''                traceback.print_exc()
                raise
            finally:
                # Release GPU for this process if it was using one
                process_id = f"worker_{i}"'''
new3 = '''                traceback.print_exc()
                # _SOFTFAIL_PATCH: skip this node; abort only on repeated failures
                self._consec_node_failures = getattr(self, "_consec_node_failures", 0) + 1
                if self._consec_node_failures >= 6:
                    raise
            else:
                self._consec_node_failures = 0
            finally:
                # Release GPU for this process if it was using one
                process_id = f"worker_{i}"'''
patch(pa, old3, new3, "_SOFTFAIL_PATCH")

import py_compile
for f in (be, pa):
    py_compile.compile(str(f), doraise=True)
print("done; syntax OK")
