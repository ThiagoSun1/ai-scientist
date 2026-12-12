import json
import logging
import time

from .utils import FunctionSpec, OutputType, opt_messages_to_list, backoff_create
from funcy import notnone, once, select_values
import openai
from rich import print

logger = logging.getLogger("ai-scientist")


OPENAI_TIMEOUT_EXCEPTIONS = (
    openai.RateLimitError,
    openai.APIConnectionError,
    openai.APITimeoutError,
    openai.InternalServerError,
)

def get_ai_client(model: str, max_retries=2) -> openai.OpenAI:
    if model.startswith("gemini"):  # _GEMINI_PATCH
        import os as _os
        client = openai.OpenAI(
            api_key=_os.environ["GEMINI_API_KEY"],
            base_url="https://generativelanguage.googleapis.com/v1beta/openai/",
            max_retries=max_retries,
        )
    elif model.startswith("ollama/"):
        client = openai.OpenAI(
            base_url="http://localhost:11434/v1", 
            max_retries=max_retries
        )
    else:
        client = openai.OpenAI(max_retries=max_retries)
    return client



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
                    elif ch == "\\":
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


def query(
    system_message: str | None,
    user_message: str | None,
    func_spec: FunctionSpec | None = None,
    **model_kwargs,
) -> tuple[OutputType, float, int, int, dict]:
    client = get_ai_client(model_kwargs.get("model"), max_retries=0)
    filtered_kwargs: dict = select_values(notnone, model_kwargs)  # type: ignore

    messages = opt_messages_to_list(system_message, user_message)
    # _USER_ROLE_PATCH: AI-Scientist sends every prompt as a lone system message.
    # Qwen3 chat templates then often stop after ~3 tokens (junk like '.org').
    # Send it as a user turn instead for Ollama models.
    if str(model_kwargs.get("model", "")).startswith(("ollama/", "gemini")) and system_message and not user_message:
        messages = [{"role": "user", "content": system_message}]

    if func_spec is not None:
        filtered_kwargs["tools"] = [func_spec.as_openai_tool_dict]
        # force the model to use the function
        filtered_kwargs["tool_choice"] = func_spec.openai_tool_choice_dict

    if filtered_kwargs.get("model", "").startswith("ollama/"):
       filtered_kwargs["model"] = filtered_kwargs["model"].replace("ollama/", "")

    t0 = time.time()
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
        assert (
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

    in_tokens = completion.usage.prompt_tokens
    out_tokens = completion.usage.completion_tokens

    info = {
        "system_fingerprint": completion.system_fingerprint,
        "model": completion.model,
        "created": completion.created,
    }

    return output, req_time, in_tokens, out_tokens, info
