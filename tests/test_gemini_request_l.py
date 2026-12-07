import json
from types import SimpleNamespace

import pytest
from google import genai
from google.genai import types
from google.genai._api_client import BaseApiClient
from google.genai.errors import ClientError

from services.agentic_rag import AgenticRAGEngine
from services.gemini_request import build_generate_config, function_response_turn


@pytest.mark.parametrize(("model", "setting", "expected"), [
    ("gemini-3.5-flash-lite", None, "LOW"),
    ("gemini-3.5-flash-lite", "", None),
    ("gemini-3.5-flash-lite", " MiNIMAL ", "MINIMAL"),
    ("gemini-2.5-flash", None, None),
    ("gemini-3-pro", None, None),
])
def test_thinking_config_only_sends_level(model, setting, expected):
    config = build_generate_config(model, thinking_level=setting)
    if expected is None:
        assert config.thinking_config is None
    else:
        assert config.thinking_config.model_dump(exclude_none=True) == {"thinking_level": expected}


def test_thinking_config_rejects_unknown_level():
    with pytest.raises(ValueError, match="GEMINI_THINKING_LEVEL"):
        build_generate_config("gemini-3.5-flash-lite", thinking_level="wrong")


@pytest.mark.llm_mocked
def test_analysis_sdk_request_schema_at_transport_boundary(monkeypatch):
    class MockTransportStop(Exception):
        pass

    captured = {}

    def fake_request(client, request, *args, **kwargs):
        captured.update(json.loads(request.data) if isinstance(request.data, (str, bytes)) else request.data)
        raise MockTransportStop

    monkeypatch.setattr(BaseApiClient, "_request_once", fake_request)
    monkeypatch.setenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
    monkeypatch.setenv("GEMINI_THINKING_LEVEL", "low")
    monkeypatch.setenv("GEMINI_ANALYSIS_TOOL_MODE", "any")
    engine = AgenticRAGEngine()
    with genai.Client(api_key="unit-test-placeholder", vertexai=False) as client:
        engine.client = client
        with pytest.raises(MockTransportStop):
            engine._analyze_request("fixture", [], {})
    declaration = captured["tools"][0]["functionDeclarations"][0]
    assert declaration["name"] == "analyze_customer_request"
    assert declaration["parameters"]["properties"]["max_price"]["type"] == "NUMBER"
    assert len(declaration["parameters"]["required"]) == 12
    assert captured["toolConfig"]["functionCallingConfig"]["mode"] == "ANY"
    assert captured["generationConfig"]["thinkingConfig"] == {"thinking_level": "LOW"}
    assert "responseMimeType" not in captured["generationConfig"]


def test_function_responses_match_ids_names_and_count():
    turn = types.Content(role="model", parts=[
        types.Part(function_call=types.FunctionCall(name="fixture", id="one"), thought_signature=b"fixture"),
        types.Part(function_call=types.FunctionCall(name="fixture")),
        types.Part(function_call=types.FunctionCall(name="other", id="three")),
    ])
    responses = function_response_turn(turn, [{"output": i} for i in range(3)])
    assert responses.role == "user"
    assert [(part.function_response.id, part.function_response.name, part.function_response.response)
            for part in responses.parts] == [
                ("one", "fixture", {"output": 0}), (None, "fixture", {"output": 1}),
                ("three", "other", {"output": 2}),
            ]
    assert turn.parts[0].thought_signature == b"fixture"
    with pytest.raises(ValueError, match="Số kết quả"):
        function_response_turn(turn, [{}])


@pytest.mark.parametrize("debug", ["0", "1"])
def test_chat_400_message_is_opt_in_and_never_exposes_secrets(monkeypatch, caplog, debug):
    engine = AgenticRAGEngine()
    fuzzy_key = "AIza" + "a" * 30
    active_key = "fixture-active-credential"
    monkeypatch.setenv("GEMINI_API_KEY", active_key)
    monkeypatch.setenv("AURA_LLM_DEBUG", debug)
    error = ClientError(400, {"error": {"message":
        f"Bad tool schema {fuzzy_key} {active_key} api_key=fixture-query-value " + "Z" * 600}})

    def reject(**kwargs):
        raise error

    engine.client = SimpleNamespace(models=SimpleNamespace(generate_content=reject))
    monkeypatch.setattr(engine, "_chat_with_local", lambda *a: {"answer": "fixture rules"})
    answer = engine.chat_with_agent("fixture")
    for secret in (fuzzy_key, active_key, "fixture-query-value"):
        assert secret not in caplog.text and secret not in json.dumps(answer)
    assert "status=400 error=ClientError" in caplog.text
    assert "Bad tool schema" not in json.dumps(answer)
    if debug == "1":
        message = next(line.split(" message=", 1)[1] for line in caplog.messages if " message=" in line)
        assert message.startswith("Bad tool schema [REDACTED] [REDACTED]") and len(message) == 500
    else:
        assert "Bad tool schema" not in caplog.text
