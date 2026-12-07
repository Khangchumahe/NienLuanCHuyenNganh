from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from services.rag_rules import missing_context_question


@pytest.mark.parametrize("question", [
    "Mẫu bên phải còn size L không?",
    "Chiếc áo hôm trước có màu trắng không?",
    "Cho mình xem mẫu trong ảnh",
    "Có mẫu nào rẻ hơn nữa không?",
    "Tư vấn phối đồ giúp mình",
    "Phối cùng chiếc váy em có sẵn",
    "Mẫu nào mặc vừa em vậy?",
])
def test_missing_context_is_not_a_catalog_search(question):
    from services.agentic_tools import db_search_products_from_rules
    from services.agentic_rag import AgenticRAGEngine
    assert missing_context_question(question)
    result = db_search_products_from_rules(question)
    assert result["status"] == "CLARIFY" and result["products"] == []
    engine = AgenticRAGEngine()
    local = engine._chat_with_local(question)
    assert local["rag_trace"]["outcome"] == "CLARIFY" and not local["recommended_products"]
    generate = Mock()
    engine.client = SimpleNamespace(models=SimpleNamespace(generate_content=generate))
    auto = engine.chat_with_agent(question)
    assert auto["rag_trace"]["outcome"] == "CLARIFY" and not auto["recommended_products"]
    generate.assert_not_called()


@pytest.mark.parametrize("question", [
    "Tìm áo nam cotton trắng size M dưới 500k",
    "Có quần tây size L còn hàng không?",
    "Gợi ý áo sơ mi công sở",
    "Tìm áo màu đỏ size M",
    "Tìm áo đỏ",
    "tim ao mau do size M",
    "SKU DEMO-AO-NAM-01-S: còn tồn kho không?",
    "Phối Áo Sơ Mi Nam Oxford Đen với quần tây",
    "Chính sách đổi trả thế nào?",
])
def test_clear_questions_are_not_intercepted(question):
    assert missing_context_question(question) is None


def test_known_context_preserves_follow_up():
    assert missing_context_question("Mẫu này còn hàng không?", has_product_context=True) is None
    assert missing_context_question("Mẫu nào mặc vừa mình?", has_measurements=True) is None


def test_recent_product_stock_uses_existing_lookup(monkeypatch):
    from services import agentic_rag as rag
    stock = Mock(return_value=[{"id": 1, "name": "Áo mẫu", "variants": [
        {"color": "Đen", "size": "M", "stock_quantity": 3}]}])
    monkeypatch.setattr(rag, "db_stock_for_products", stock)
    engine = rag.AgenticRAGEngine()
    result = engine._chat_with_local("Mẫu này còn hàng không?", recent_product_ids=[1])
    stock.assert_called_once_with([1])
    assert result["rag_trace"]["outcome"] == "IN_STOCK"
