from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from services.agentic_rag import AgenticRAGEngine


@pytest.mark.parametrize(("question", "history"), [
    ("cao 1m70 nặng 65kg áo sơ mi", []),
    ("Mình cao 1m62 nên mặc size nào?", []),
    ("Vậy mình chọn size nào?", [{"role": "user", "content": "Mình cao 1m64, nặng 53kg."}]),
])
def test_size_without_gender_asks_before_mock_gemini(question, history):
    generate = Mock(return_value=SimpleNamespace(text="Bạn thử size M nhé."))
    engine = AgenticRAGEngine()
    engine.client = SimpleNamespace(models=SimpleNamespace(generate_content=generate))

    result = engine.chat_with_agent(question, history)

    assert result["answer"].endswith("Bạn mua cho nam hay nữ ạ?")
    assert result["recommended_products"] == []
    assert result["rag_trace"]["outcome"] == "CLARIFY"
    assert result["rag_trace"]["gemini"]["status"] == "skipped_clarification"
    generate.assert_not_called()


def test_rules_mode_asks_before_showing_any_size_suggestion():
    engine = AgenticRAGEngine()
    result = engine._chat_with_local("Mình cao 1m68, nặng 58kg, nên mặc size nào?")
    assert result["answer"].endswith("Bạn mua cho nam hay nữ ạ?")
    assert result["recommended_products"] == []


@pytest.mark.parametrize(("question", "profile", "expected_gender"), [
    ("Áo sơ mi nam cho người cao 1m75, nặng 69kg mặc size nào?", {}, "nam"),
    ("Mình cao 1m68, nặng 58kg, áo sơ mi mặc size nào?", {"gender": "nữ"}, "nữ"),
])
def test_known_gender_still_reaches_existing_gemini_pipeline(question, profile, expected_gender):
    analysis = SimpleNamespace(name="analyze_customer_request", args={"intent": "size_advice"})
    generate = Mock(side_effect=[
        SimpleNamespace(function_calls=[analysis]),
        SimpleNamespace(text="Bạn thử size M nhé."),
    ])
    engine = AgenticRAGEngine()
    engine.client = SimpleNamespace(models=SimpleNamespace(generate_content=generate))
    engine._fulfill_request = Mock(return_value={"intent": "SIZE_ADVICE"})

    result = engine.chat_with_agent(question, customer_profile=profile)

    assert result["answer"] == "Bạn thử size M nhé."
    assert result["customer_profile"]["gender"] == expected_gender
    assert generate.call_count == 2
