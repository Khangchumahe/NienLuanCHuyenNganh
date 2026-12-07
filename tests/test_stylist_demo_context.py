"""Targeted demo conversation regressions, independent of the frozen cohort."""
from services.agentic_rag import AgenticRAGEngine, _effective_query
from services.rag_rules import query_constraints, detect_gender


def test_gender_reply_preserves_size_intent_and_weight():
    first = "Tôi nặng 150kg thì mặc size gì?"
    history = [{"role": "user", "content": first},
               {"role": "assistant", "content": "Bạn mua cho nam hay nữ ạ?"}]
    result = AgenticRAGEngine()._chat_with_local("Mua cho nam", history)
    assert result["rag_trace"]["intent"] == "SIZE_ADVICE"
    assert "chiều cao" in result["answer"].lower()
    assert not result["recommended_products"]


def test_height_reply_preserves_gender_and_weight():
    history = ["Tôi nặng 150kg thì mặc size gì?", "Mua cho nam"]
    query = _effective_query("Cao 190 cm", history)
    measurements = query_constraints(query)
    assert measurements["height"] == 190 and measurements["weight"] == 150
    assert detect_gender(query) == "nam"
    result = AgenticRAGEngine()._chat_with_local("Cao 190 cm", [{"role":"user","content":x} for x in history])
    assert result["rag_trace"]["intent"] == "SIZE_ADVICE"
    assert "6XL" in result["answer"]
    assert not result["recommended_products"]


def test_unrelated_turn_breaks_size_chain():
    q = _effective_query("Mua cho nam", ["Tôi nặng 150kg thì mặc size gì?", "Chính sách đổi trả thế nào?"])
    assert q == "Mua cho nam"


def test_reset_only_stylist_profile(monkeypatch):
    import app as module
    monkeypatch.setenv("CHATBOT_MODE", "rules")
    monkeypatch.setattr(module, "_chat_rate_allowed", lambda _: True)
    client = module.app.test_client()
    with client.session_transaction() as sess:
        sess["aura_stylist_profile"] = {"weight_kg":150,"gender":"nam"}
        sess["unrelated_marker"] = "keep"
    response=client.post("/api/ai/chat",json={"message":"Chính sách đổi trả thế nào?","reset_context":True})
    assert response.status_code == 200
    with client.session_transaction() as sess:
        assert not sess["aura_stylist_profile"].get("weight_kg")
        assert sess["unrelated_marker"] == "keep"


def test_gender_reply_retains_immediate_catalog_request():
    q = _effective_query("Mua cho nam", ["Tìm áo sơ mi"])
    assert "Tìm áo sơ mi" in q and detect_gender(q) == "nam"


def test_size_chain_cannot_scan_past_policy_after_short_reply():
    q = _effective_query("Cao 190 cm", ["Tôi nặng 150kg thì mặc size gì?", "Chính sách đổi trả thế nào?", "Mua cho nam"])
    assert q == "Cao 190 cm"
