import app as app_module


def test_chatbot_emergency_switch_returns_disabled_flag(monkeypatch):
    client = app_module.app.test_client()
    monkeypatch.setenv("CHATBOT_ENABLED", "0")
    response = client.post("/api/ai/chat", json={"message": "xin chào"})
    data = response.get_json()["data"]
    assert response.status_code == 200
    assert data["degraded"] is True
    assert data["mode"] == "disabled"


def test_chatbot_without_key_uses_rules_and_marks_degraded(monkeypatch):
    client = app_module.app.test_client()
    monkeypatch.setenv("CHATBOT_ENABLED", "1")
    monkeypatch.setenv("CHATBOT_MODE", "auto")
    monkeypatch.setattr(app_module.agentic_ai, "client", None)
    response = client.post("/api/ai/chat", json={"message": "Bạn là ai?"})
    data = response.get_json()["data"]
    assert response.status_code == 200
    assert data["degraded"] is True
    assert data["mode"] == "rules"
    assert "AURA Stylist" in data["answer"]


def test_exhausted_llm_quota_falls_back_to_rules(monkeypatch):
    client = app_module.app.test_client()
    monkeypatch.setenv("CHATBOT_MODE", "auto")
    monkeypatch.setenv("CHATBOT_DAILY_CALL_LIMIT", "0")
    monkeypatch.setattr(app_module.agentic_ai, "client", object())
    def must_not_call(*args, **kwargs):
        raise AssertionError("LLM path should not run after quota exhaustion")
    monkeypatch.setattr(app_module.agentic_ai, "chat_with_agent", must_not_call)
    response = client.post("/api/ai/chat", json={"message": "Bạn là ai?"})
    data = response.get_json()["data"]
    assert response.status_code == 200
    assert data["degraded"] is True and data["mode"] == "rules"


def test_llm_answer_cache_and_catalog_invalidation(monkeypatch):
    client = app_module.app.test_client()
    from services.chatbot_guardrails import clear_cache
    from database.db import get_db_connection

    clear_cache()
    monkeypatch.setenv("CHATBOT_MODE", "auto")
    monkeypatch.setenv("CHATBOT_DAILY_CALL_LIMIT", "50")
    monkeypatch.setattr(app_module.agentic_ai, "client", object())
    calls = []
    def fake_chat(*args, **kwargs):
        calls.append(1)
        return {"answer": "Có thể chọn áo linen.", "recommended_products": [],
                "rag_trace": {"generation_mode": "gemini_generated"}}
    monkeypatch.setattr(app_module.agentic_ai, "chat_with_agent", fake_chat)
    first = client.post("/api/ai/chat", json={"message": "Gợi ý áo linen"}).get_json()["data"]
    second = client.post("/api/ai/chat", json={"message": "  GỢI Ý áo   linen "}).get_json()["data"]
    assert len(calls) == 1
    assert second["cache_hit"] is True

    conn = get_db_connection()
    try:
        conn.execute("UPDATE products SET price=price+1 WHERE id=(SELECT MIN(id) FROM products)")
        conn.commit()
    finally:
        conn.close()
    client.post("/api/ai/chat", json={"message": "Gợi ý áo linen"})
    assert len(calls) == 2


def test_order_lookup_questions_are_excluded_from_response_cache(monkeypatch):
    client = app_module.app.test_client()
    from services.chatbot_guardrails import catalog_cache_version, get_cached, put_cached

    version = catalog_cache_version()
    question = "Tra cứu đơn ORD-EXAMPLE"
    put_cached(question, version, {"answer": "private"})
    assert get_cached(question, version) is not None  # helper is generic; endpoint must bypass it
    monkeypatch.setenv("CHATBOT_MODE", "auto")
    monkeypatch.setattr(app_module.agentic_ai, "client", object())
    calls = []
    monkeypatch.setattr(app_module.agentic_ai, "chat_with_agent", lambda *a, **k: calls.append(1) or {
        "answer": "Mã đơn không được tìm thấy.", "recommended_products": [],
        "rag_trace": {"generation_mode": "gemini_generated"}})
    client.post("/api/ai/chat", json={"message": question})
    client.post("/api/ai/chat", json={"message": question})
    assert len(calls) == 2


def test_personal_contact_fields_are_removed_from_llm_prompts(monkeypatch):
    from services.agentic_rag import AgenticRAGEngine

    engine = AgenticRAGEngine()
    engine.client = object()
    monkeypatch.setattr(engine, "_gemini_circuit_is_open", lambda: False)
    prompts = []
    def analyze(query, history, profile):
        prompts.extend([query, *(item['content'] for item in history)])
        return {"intent": "greeting"}
    monkeypatch.setattr(engine, "_analyze_request", analyze)
    monkeypatch.setattr(engine, "_fulfill_request", lambda *args: {"intent":"GREETING","answer_context":{},"products":[],"retrieved_chunks":[]})
    monkeypatch.setattr(engine, "_generate_answer", lambda *args: "Xin chào.")
    engine.chat_with_agent("email minh@example.test, SĐT 0912345678, địa chỉ: 12 Lê Lợi, Quận 1")
    combined = " ".join(prompts)
    assert "minh@example.test" not in combined
    assert "0912345678" not in combined
    assert "12 Lê Lợi" not in combined


def test_log_filter_masks_sdk_key_material():
    import io
    import logging
    from services.chatbot_guardrails import SecretRedactionFilter

    stream = io.StringIO()
    handler = logging.StreamHandler(stream)
    handler.addFilter(SecretRedactionFilter())
    logger = logging.getLogger("test.secret.redaction")
    logger.handlers[:] = [handler]
    logger.propagate = False
    logger.error("SDK failed URL=%s token=%s", "https://example.test/?key=do-not-log", "AIza" + "X" * 32)
    output = stream.getvalue()
    assert "do-not-log" not in output
    assert "AIza" not in output
