"""Gemini request configuration shared by the chatbot and diagnostics."""

import os
import re

try:
    from google.genai import types
except ImportError:
    types = None


THINKING_LEVELS = ("minimal", "low", "medium", "high")
_KEY_ASSIGNMENT = re.compile(
    r"""(?i)(\b(?:[\w-]*api[_ -]?key|key)\b["']?\s*[:=]\s*)(?:"[^"]*"|'[^']*'|[^\s&;,}\]]+)"""
)


def gemini_http_status(error):
    try:
        return int(getattr(error, "code", None) or getattr(error, "status_code", None))
    except (TypeError, ValueError):
        return None


def gemini_error_details(error):
    """Return an HTTP code and a bounded, redacted provider message."""
    from services.chatbot_guardrails import sanitize_secret

    message = str(getattr(error, "message", None) or "")
    message = _KEY_ASSIGNMENT.sub(r"\1[REDACTED]", message)
    for name in ("GEMINI_API_KEY", "GOOGLE_API_KEY"):
        secret = os.environ.get(name, "").strip()
        if secret:
            message = message.replace(secret, "[REDACTED]")
    message = sanitize_secret(message).replace("[REDACTED_KEY]", "[REDACTED]")
    return gemini_http_status(error), " ".join(message.split())[:500]


def build_generate_config(model, *, thinking_level=None, system_instruction=None,
                          temperature=None, max_output_tokens=None, tools=None,
                          function_mode=None, allowed_function_names=None):
    """None selects the app default. An explicit empty string omits thinking config."""
    if thinking_level is None:
        is_gemini_3_flash = re.match(r"gemini-3(?:\.\d+)?-flash(?:-|$)", model.rsplit("/", 1)[-1])
        thinking_level = "low" if is_gemini_3_flash else ""
    level = thinking_level.strip().lower()
    if level and level not in THINKING_LEVELS:
        raise ValueError("GEMINI_THINKING_LEVEL phải là minimal, low, medium, high hoặc để trống.")
    config = {
        "system_instruction": system_instruction,
        "temperature": temperature,
        "max_output_tokens": max_output_tokens,
        "tools": tools,
        "thinking_config": {"thinking_level": level.upper()} if level else None,
    }
    if tools:
        config["automatic_function_calling"] = {"disable": True}
    if function_mode:
        config["tool_config"] = {"function_calling_config": {
            "mode": function_mode, "allowed_function_names": allowed_function_names,
        }}
    # The SDK accepts callable tools only through a GenerateContentConfig object.
    return types.GenerateContentConfig(**{key: value for key, value in config.items() if value is not None})


def function_response_turn(model_content, results):
    """Preserve the model turn separately and reply to every call in part order."""
    calls = [part.function_call for part in model_content.parts if part.function_call]
    if not calls or len(calls) != len(results):
        raise ValueError("Số kết quả công cụ phải khớp số function_call.")
    parts = []
    for call, result in zip(calls, results):
        if not call.name:
            raise ValueError("function_call thiếu tên.")
        parts.append(types.Part(function_response=types.FunctionResponse(
            id=call.id, name=call.name, response=result,
        )))
    return types.Content(role="user", parts=parts)
