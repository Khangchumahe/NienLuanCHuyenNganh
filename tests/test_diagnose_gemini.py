from types import SimpleNamespace
from unittest.mock import Mock

from google.genai import types
from google.genai.errors import ClientError

from evaluation.diagnose_gemini import diagnose


def test_diagnostic_steps_and_complete_tool_turn():
    model_turn = types.Content(role="model", parts=[
        types.Part(function_call=types.FunctionCall(name="analyze_customer_request", id="alpha"),
                   thought_signature=b"opaque fixture"),
        types.Part(function_call=types.FunctionCall(name="analyze_customer_request", id="beta")),
    ])
    text = SimpleNamespace(text="fixture")
    called = SimpleNamespace(candidates=[SimpleNamespace(content=model_turn)])
    generate = Mock(side_effect=[*[text] * 7, called, text])
    rows, attempts = diagnose(SimpleNamespace(models=SimpleNamespace(generate_content=generate)), "gemini-3.5-flash-lite")

    requests = [call.kwargs for call in generate.call_args_list]
    assert attempts == 9 and all(row[1:3] == ("PASS", "2xx") for row in rows)
    assert "config" not in requests[0]
    assert set(requests[1]["config"].model_dump(exclude_none=True)) == {"system_instruction"}
    assert requests[2]["config"].max_output_tokens == 128
    assert requests[2]["config"].thinking_config is None
    assert [request["config"].thinking_config.thinking_level for request in requests[3:7]] == [
        "MINIMAL", "LOW", "MEDIUM", "HIGH",
    ]
    assert requests[7]["config"].tool_config.function_calling_config.mode == "ANY"
    assert requests[7]["config"].thinking_config.thinking_level == "LOW"
    _, original, tool_reply = requests[8]["contents"]
    assert original is model_turn
    assert [part.function_response.id for part in tool_reply.parts] == ["alpha", "beta"]
    assert all(part.function_response.name == "analyze_customer_request" for part in tool_reply.parts)


def test_diagnostic_redacts_and_stops_on_provider_error(monkeypatch):
    key = "AIza" + "z" * 30
    monkeypatch.setenv("GEMINI_API_KEY", key)
    generate = Mock(side_effect=ClientError(400, {"error": {"message": "Invalid request ?key=" + key}}))
    rows, attempts = diagnose(SimpleNamespace(models=SimpleNamespace(generate_content=generate)),
                              "fixture-model", stop_on_error=True)
    assert attempts == generate.call_count == 1
    assert rows[0][1:3] == ("FAIL", 400)
    assert "[REDACTED]" in rows[0][3] and key not in rows[0][3]


def test_diagnostic_never_sends_more_than_the_cap():
    generate = Mock(return_value=SimpleNamespace(text="fixture"))
    rows, attempts = diagnose(SimpleNamespace(models=SimpleNamespace(generate_content=generate)),
                              "fixture-model", max_calls=2)
    assert attempts == generate.call_count == 2
    assert [row[1] for row in rows] == ["PASS", "PASS", *["SKIP"] * 7]
