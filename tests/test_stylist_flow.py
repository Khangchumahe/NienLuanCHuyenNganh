from unittest.mock import Mock
from types import SimpleNamespace


def test_chat_calls_gemini_for_analysis_and_final_natural_language(monkeypatch):
    from services.agentic_rag import AgenticRAGEngine

    engine = AgenticRAGEngine()
    engine.client = object()
    analysis = {"intent": "product_search", "product_type": "áo sơ mi", "gender": "nam"}
    evidence = {"answer_context": {"status": "OK"}, "products": [{"id": 10}]}
    engine._analyze_request = Mock(return_value=analysis)
    engine._fulfill_request = Mock(return_value=evidence)
    engine._generate_answer = Mock(return_value="Gemini đã viết câu trả lời.")

    result = engine.chat_with_agent("Tìm áo sơ mi", [{"role": "user", "content": "Tôi cao 1m70"}])

    assert result["answer"] == "Gemini đã viết câu trả lời."
    assert result["rag_trace"]["gemini"]["status"] == "called"
    assert result["rag_trace"]["generation_mode"] == "gemini_generated"
    engine._analyze_request.assert_called_once()
    engine._generate_answer.assert_called_once()


def test_live_pipeline_uses_two_mocked_gemini_calls_without_network():
    from services.agentic_rag import AgenticRAGEngine

    analysis_call = SimpleNamespace(
        name="analyze_customer_request",
        args={"intent": "greeting", "product_type": "", "gender": "", "occasion": "",
              "style": "", "size": "", "color": "", "max_price": 0,
              "height_cm": 0, "weight_kg": 0, "material": "", "product_name": ""},
    )
    generate = Mock(side_effect=[
        SimpleNamespace(function_calls=[analysis_call]),
        SimpleNamespace(text="Chào bạn, AURA Stylist đây ạ!"),
    ])
    engine = AgenticRAGEngine()
    engine.client = SimpleNamespace(models=SimpleNamespace(generate_content=generate))

    result = engine.chat_with_agent("Xin chào")

    assert generate.call_count == 2
    assert result["answer"] == "Chào bạn, AURA Stylist đây ạ!"
    assert result["rag_trace"]["generation_mode"] == "gemini_generated"


def test_short_followup_uses_server_side_customer_profile():
    from services.agentic_rag import AgenticRAGEngine

    engine = AgenticRAGEngine()
    engine.client = object()
    engine._analyze_request = Mock(return_value={"intent": "product_search"})
    engine._fulfill_request = Mock(return_value={"answer_context": {}, "products": []})
    engine._generate_answer = Mock(return_value="Đang tìm sơ mi nam theo số đo.")
    profile = {
        "product_type": "áo sơ mi", "occasion": "công sở",
        "height_cm": 170, "weight_kg": 65,
    }

    result = engine.chat_with_agent("mua cho nam", customer_profile=profile)

    assert result["customer_profile"]["gender"] == "nam"
    assert engine._analyze_request.call_args.args[2]["product_type"] == "áo sơ mi"
    assert result["rag_trace"]["parameters"]["gender"] == "nam"


def test_no_gemini_returns_explicit_fallback_notice():
    from services.agentic_rag import AgenticRAGEngine

    engine = AgenticRAGEngine()
    engine.client = None
    result = engine.chat_with_agent("Tìm áo sơ mi nam")
    assert "Gemini hiện không khả dụng" in result["answer"]
    assert result["rag_trace"]["gemini"]["status"] == "unavailable"
    assert result["rag_trace"]["generation_mode"] == "template_fallback"


def test_gemini_function_call_history_is_bounded_to_ten_messages(monkeypatch):
    from services.agentic_rag import AgenticRAGEngine

    engine = AgenticRAGEngine()
    engine.client = object()
    engine._analyze_request = Mock(return_value={"intent": "greeting"})
    engine._fulfill_request = Mock(return_value={"answer_context": {}, "products": []})
    engine._generate_answer = Mock(return_value="Xin chào.")
    history = [{"role": "user", "content": f"turn-{index}"} for index in range(15)]

    engine.chat_with_agent("Xin chào", history)

    sent_history = engine._analyze_request.call_args.args[1]
    assert len(sent_history) == 10
    assert sent_history[0]["content"] == "turn-5"


def test_chat_api_keeps_customer_profile_in_flask_session(monkeypatch):
    import app as app_module

    monkeypatch.setenv("CHATBOT_MODE", "auto")
    app_module.rate_limiter.entries.clear()
    agent = Mock()

    def respond(*args):
        profile = {**args[5], "gender": "nam", "product_type": "áo sơ mi"}
        return {"answer": "Đang tìm.", "recommended_products": [],
                "customer_profile": profile, "rag_trace": {"generation_mode": "gemini_generated"}}

    agent.chat_with_agent.side_effect = respond
    monkeypatch.setattr(app_module, "agentic_ai", agent)
    client = app_module.app.test_client()
    first = client.post("/api/ai/chat", json={"message": "Tôi cao 1m70 nặng 65kg áo sơ mi"})
    assert first.status_code == 200
    second = client.post("/api/ai/chat", json={"message": "mua cho nam"})
    assert second.status_code == 200
    assert agent.chat_with_agent.call_args_list[1].args[5]["gender"] == "nam"
    assert agent.chat_with_agent.call_args_list[1].args[5]["product_type"] == "áo sơ mi"


def test_dress_office_search_hard_filters_occasion_instead_of_only_scoring():
    from pathlib import Path

    from database import db
    from seed_products import seed_catalog
    from services.agentic_tools import db_search_products

    import tempfile

    with tempfile.TemporaryDirectory(prefix="aura-chat-rag-") as folder:
        path = Path(folder) / "demo.db"
        seed_catalog(path, write_index_html=False, image_dir=Path(folder) / "images")
        original = db.DB_PATH
        db.DB_PATH = str(path)
        try:
            result = db_search_products(
                category="Đầm & Váy Nữ", keyword="đầm công sở",
                occasion="công sở", in_stock_only=True,
            )
        finally:
            db.DB_PATH = original

    assert result["status"] == "OK"
    assert result["products"]
    assert all(
        any(term in product["style"].casefold() for term in ("công sở", "văn phòng", "đi làm"))
        for product in result["products"]
    )


def test_structured_stylist_search_uses_occasion_gender_measurements_and_cosine(tmp_path, monkeypatch):
    from database import db
    from seed_products import seed_catalog
    from services.agentic_rag import AgenticRAGEngine

    path = tmp_path / "styled-catalog.db"
    seed_catalog(path, write_index_html=False, image_dir=tmp_path / "images")
    monkeypatch.setattr(db, "DB_PATH", str(path))
    engine = AgenticRAGEngine()
    analysis = {
        "intent": "product_search", "product_type": "đầm & váy", "gender": "nữ",
        "occasion": "công sở", "height_cm": 160, "weight_kg": 50,
    }
    evidence = engine._fulfill_request(
        "Cao 1m60 nặng 50kg tìm đầm công sở", analysis,
        {"height_cm": 160, "weight_kg": 50}, None,
    )
    assert evidence["products"], evidence["answer_context"]
    assert evidence["outcome"] == "MEASUREMENT_CONFLICT"
    assert evidence["answer_context"]["size_note"]
    assert all("nữ" in product["name"].casefold() or "váy" in product["name"].casefold()
               or "đầm" in product["name"].casefold() for product in evidence["products"])
    assert all(product["fit_sizes"] for product in evidence["products"])
    assert all(item["similarity_score"] >= 0 for item in evidence["retrieved_chunks"])

