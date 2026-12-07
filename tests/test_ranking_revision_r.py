from unittest.mock import Mock

import pytest

from seed_products import seed_catalog


@pytest.fixture
def catalog(tmp_path, monkeypatch):
    from database import db
    path = tmp_path / "seed.sqlite"
    seed_catalog(path, write_index_html=False, image_dir=tmp_path / "images")
    monkeypatch.setattr(db, "DB_PATH", str(path))


def test_internal_candidates_are_not_limited_by_public_tool(catalog):
    from services.agentic_tools import _search_catalog_candidates, db_search_products
    internal = _search_catalog_candidates(category="áo", keyword="")
    public = db_search_products(category="áo", keyword="", limit=150)
    assert internal["status"] == public["status"] == "OK"
    assert len(internal["products"]) > 5
    assert len(public["products"]) <= 5


def test_rerank_can_select_candidate_after_fifth(monkeypatch):
    from services import agentic_rag as rag
    rows = [{"id": i, "name": f"Mẫu {i}", "category": "Áo Nam",
             "price": 300000, "product_ids": [i]} for i in range(1, 9)]
    search = Mock(return_value={"status": "OK", "count": 8, "products": rows})
    monkeypatch.setattr(rag, "_search_catalog_candidates", search)
    index = Mock()
    index.knowledge_base = [{"product_id": i, "tokens": {"rank": i}} for i in range(1, 9)]
    index._tokenize.return_value = ["rank"]
    index._compute_cosine_similarity.side_effect = lambda _, tokens: tokens["rank"] / 10
    monkeypatch.setattr(rag, "RAGEngine", lambda: index)
    result = rag.AgenticRAGEngine()._fulfill_request(
        "Tìm áo nam", {"intent": "product_search"}, {}, None)
    assert [row["id"] for row in result["products"]] == [8, 7, 6]
    assert index._compute_cosine_similarity.call_count == 8
    verified = result["answer_context"]["verified_search"]
    assert verified["candidate_count"] == 8
    assert verified["count"] == 3


def test_raw_constraints_override_wrong_analysis(catalog):
    from database.db import get_product_by_id
    from services.agentic_rag import AgenticRAGEngine
    from services.rag_rules import fold, selling_price
    result = AgenticRAGEngine()._fulfill_request(
        "Tìm áo sơ mi nam cotton màu đen size S dưới 500k",
        {"intent": "product_search", "product_type": "quần", "gender": "nữ",
         "material": "polyester", "color": "trắng", "size": "XL", "max_price": 1000000}, {}, None)
    assert result["products"], result["answer_context"]
    for card in result["products"]:
        item = get_product_by_id(card["id"])
        assert "nam" in fold(item["category_name"])
        assert "so mi" in fold(item["name"])
        assert "cotton" in fold(item["material"])
        assert selling_price(item) < 500000
        assert any(fold(v["color"]) == "den" and v["size"] == "S" and v["stock_quantity"] > 0
                   for v in item["variants"])
    assert result["parameters"]["color"] == "đen"
    assert result["parameters"]["size"] == "S"


def test_profile_retains_explicit_facts_for_generation_and_next_turn():
    from services.agentic_rag import _merge_customer_profile
    profile = _merge_customer_profile(
        "Tìm áo sơ mi nam cotton màu đen size S dưới 500k",
        {}, {"gender": "nữ", "product_type": "quần", "material": "polyester",
             "color": "trắng", "size": "XL", "max_price": 1000000})
    assert profile["gender"] == "nam"
    assert profile["product_type"] == "áo sơ mi"
    assert profile["material"] == "cotton"
    assert profile["size"] == "S"
    assert profile["color"] == "đen"
    assert profile["max_price"] == 500000
