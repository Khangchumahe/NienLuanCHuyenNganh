"""Run six sample AURA Stylist conversations and print answers plus trace summaries.

Use --live to allow Gemini API requests using the already configured environment.
Without --live, the script exercises the explicit local fallback without network calls.
"""

import argparse
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

SAMPLE_CONVERSATIONS = [
    [
        "Tôi cao 1m70 nặng 65kg muốn tìm áo sơ mi đi làm",
        "mua cho nam",
    ],
    ["Cao 1m60 nặng 50kg tìm đầm công sở"],
    ["Tôi muốn áo khoác gió đi phượt, size M"],
    ["Có áo len nam giá dưới 500k không?"],
    ["áo thun màu đen còn size M không?"],
]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--live", action="store_true",
        help="Call Gemini using GEMINI_API_KEY from the environment.",
    )
    args = parser.parse_args(argv)
    if args.live:
        if os.environ.get('APP_ENV', '').lower() in {'test', 'testing', 'eval', 'evaluation'}:
            raise SystemExit('Từ chối live chat trong chế độ test/eval.')
        if not os.environ.get('AURA_DB_PATH'):
            raise SystemExit('Từ chối chạy chat mẫu: hãy đặt AURA_DB_PATH tường minh tới DB tạm.')
    else:
        os.environ["GEMINI_API_KEY"] = ""
        if os.environ.get('APP_ENV', '').lower() in {'test', 'testing', 'eval', 'evaluation'} and not os.environ.get('AURA_DB_PATH'):
            raise SystemExit('Từ chối chạy trong chế độ test/eval: cần AURA_DB_PATH tường minh tới DB tạm.')

    from services.agentic_rag import AgenticRAGEngine

    engine = AgenticRAGEngine()
    number = 0
    for conversation in SAMPLE_CONVERSATIONS:
        history = []
        profile = {}
        for message in conversation:
            number += 1
            response = engine.chat_with_agent(
                message, history, customer_profile=profile,
            )
            profile = response.get("customer_profile", profile)
            trace = response.get("rag_trace", {})
            print(f"[{number}] Bạn: {message}")
            print(f"    Bot: {response.get('answer', '')}")
            print(
                "    Gemini: "
                f"{trace.get('gemini', {}).get('status', 'unknown')} · "
                f"{trace.get('gemini', {}).get('message', '')}"
            )
            print(f"    Tham số: {trace.get('parameters', {})}")
            for item in trace.get("retrieved_chunks", []):
                print(
                    "    Sản phẩm: "
                    f"{item.get('product_name')} · score={item.get('similarity_score')} · "
                    f"màu={item.get('available_colors', [])} · size={item.get('fit_sizes', [])}"
                )
            history.extend([
                {"role": "user", "content": message},
                {"role": "assistant", "content": response.get("answer", "")},
            ])
            history = history[-10:]
            print()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
