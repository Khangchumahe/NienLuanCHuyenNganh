"""Diagnose Gemini request compatibility with one API attempt per step."""

import argparse
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ""):
    sys.path.insert(0, str(ROOT))

from services.agentic_rag import ANALYSIS_SYSTEM_INSTRUCTION, analysis_tool_options, analysis_tools
from services.gemini_request import THINKING_LEVELS, build_generate_config, function_response_turn, gemini_error_details


def diagnose(client, model, *, thinking_level=None, tool_mode="ANY", max_calls=12, stop_on_error=False):
    rows = []
    attempts = 0
    model_turn = None
    text_prompt = "Trả lời ngắn bằng tiếng Việt: cửa hàng thời trang bán áo sơ mi."
    analysis_prompt = '{"recent_conversation":[],"customer_profile":{},"latest_message":"Tìm áo sơ mi trắng size M"}'
    settings = {"system_instruction": ANALYSIS_SYSTEM_INSTRUCTION, "temperature": 0, "max_output_tokens": 128}
    steps = [
        (1, "Văn bản", {}),
        (2, "System instruction", {"system_instruction": settings["system_instruction"]}),
        (3, "Generation config", settings),
        *((4, f"Thinking {level}", {**settings, "thinking_level": level}) for level in THINKING_LEVELS),
        (5, "Khai báo hàm", None),
        (6, "Function response", None),
    ]
    for stage, label, options in steps:
        step = f"{stage}. {label}"
        if attempts >= max_calls:
            rows.append((step, "SKIP", None, "Đã tới --max-calls."))
            continue
        if stage == 6 and model_turn is None:
            rows.append((step, "SKIP", None, "Bước 5 chưa trả về function_call hợp lệ."))
            continue
        try:
            request = {"model": model, "contents": text_prompt}
            if stage == 6:
                from google.genai import types

                calls = [part.function_call for part in model_turn.parts if part.function_call]
                tool_turn = function_response_turn(model_turn, [{"output": {"received": True}} for _ in calls])
                request["contents"] = [
                    types.Content(role="user", parts=[types.Part(text=analysis_prompt)]), model_turn, tool_turn,
                ]
                options = {**settings, "tools": analysis_tools(), "function_mode": "NONE",
                           "thinking_level": thinking_level}
            elif stage == 5:
                request["contents"] = analysis_prompt
                options = {**settings, **analysis_tool_options(tool_mode), "thinking_level": thinking_level}
            if options:
                request["config"] = build_generate_config(model, **{"thinking_level": "", **options})
            attempts += 1
            response = client.models.generate_content(**request)
            if stage == 5:
                candidates = response.candidates or []
                content = candidates[0].content if candidates else None
                calls = [part.function_call for part in (content.parts or []) if part.function_call] if content else []
                if not calls or any(call.name != "analyze_customer_request" for call in calls):
                    rows.append((step, "FAIL", None, "Model không trả về function_call phân tích hợp lệ."))
                    if stop_on_error:
                        break
                    continue
                model_turn = content
            message = "Phản hồi hợp lệ."
            if stage != 5 and not (getattr(response, "text", None) or "").strip():
                message = "API chấp nhận request nhưng không trả văn bản."
            rows.append((step, "PASS", "2xx", message))
        except Exception as error:
            status, message = gemini_error_details(error)
            rows.append((step, "FAIL", status, f"{type(error).__name__}: {message}" if message else type(error).__name__))
            if stop_on_error:
                break
    return rows, attempts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", default=os.environ.get("GEMINI_MODEL", "gemini-3.5-flash-lite"))
    parser.add_argument("--stop-on-error", action="store_true")
    parser.add_argument("--max-calls", type=int, default=12)
    args = parser.parse_args()
    if args.max_calls < 1:
        parser.error("--max-calls phải >= 1.")
    key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not key or key == "your_gemini_api_key_here":
        parser.error("Cần đặt GEMINI_API_KEY trong phiên PowerShell.")
    try:
        from google import genai

        with genai.Client(api_key=key, vertexai=False, http_options={
            "timeout": 15000, "retry_options": {"attempts": 1},
        }) as client:
            rows, attempts = diagnose(
                client, args.model, max_calls=args.max_calls, stop_on_error=args.stop_on_error,
                thinking_level=os.environ.get("GEMINI_THINKING_LEVEL"),
                tool_mode=os.environ.get("GEMINI_ANALYSIS_TOOL_MODE", "any").strip().upper(),
            )
    except Exception as error:
        status, message = gemini_error_details(error)
        print(f"Khởi tạo FAIL | {status or '-'} | {type(error).__name__} {message}", file=sys.stderr)
        return 1
    print("Bước | Kết quả | HTTP | Thông báo")
    for step, outcome, status, message in rows:
        print(f"{step} | {outcome} | {status or '-'} | {message}")
    print(f"Lượt gọi SDK: {attempts}/{args.max_calls}")
    return int(any(outcome == "FAIL" for _, outcome, _, _ in rows))


if __name__ == "__main__":
    raise SystemExit(main())
