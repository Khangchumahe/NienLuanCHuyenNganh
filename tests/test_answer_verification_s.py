from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from services.answer_verification import money_claims, verify_catalog_answer


@pytest.mark.parametrize(("text", "expected"), [
    ("399.000đ", 399000), ("399,000 VNĐ", 399000), ("399k", 399000),
    ("1,2 triệu", 1200000), ("1.200.000 đồng", 1200000), ("450 nghìn", 450000),
])
def test_explicit_vnd_normalization(text, expected):
    assert list(money_claims(text)) == [Decimal(expected)]


def test_numbers_without_money_units_are_not_prices():
    assert list(money_claims("Size 32, nặng 65kg, cao 170 cm, còn 13 chiếc.")) == []


def search_evidence(status="OK"):
    return {"intent": "PRODUCT_SEARCH", "outcome": status,
            "answer_context": {"verified_search": {
                "status": status, "products": [
                    {"id": 1, "name": "Áo Cotton", "price": 499000, "discount_price": 399000}]}},
            "products": [{"id": 1, "name": "Áo Cotton", "price": 399000}]}


def test_price_guard_does_not_accept_unverified_price_from_profile_or_review():
    evidence = search_evidence()
    evidence["parameters"] = {"max_price": 199000}
    evidence["retrieved_chunks"] = [{"comment": "199k"}]
    result, report = verify_catalog_answer("Áo chỉ 199k.", evidence)
    assert "399.000đ" in result and "199" not in result
    assert report == {"status": "replaced", "reasons": ["unsupported_price_amount"]}


def test_verified_amount_preserves_natural_language():
    answer = "Áo giảm từ 499k còn 399.000đ nhé."
    assert verify_catalog_answer(answer, search_evidence()) == (
        answer, {"status": "no_checked_conflict", "reasons": []})


def test_near_match_template_preserves_disclaimer():
    result, _ = verify_catalog_answer("Mẫu này đúng ý bạn, giá 100k.", search_evidence("NEAR_MATCH"))
    assert "chưa có mẫu khớp chính xác" in result


@pytest.mark.parametrize(("status", "quantity", "expected"), [
    ("IN_STOCK", 13, "còn 13 chiếc"), ("OUT_OF_STOCK", 0, "hết hàng"),
    ("NO_MATCH", None, "chưa tìm thấy"), ("NO_VARIANT", None, "không khớp"),
])
def test_exact_sku_renders_only_verified_stock(status, quantity, expected):
    variants = [] if quantity is None else [
        {"name": "Áo Cotton", "size": "S", "color": "Đen", "stock_quantity": quantity}]
    evidence = {"answer_context": {"verified_stock": {
        "sku": "DEMO-AO-01-S", "status": status, "variants": variants}}}
    text, report = verify_catalog_answer("SKU FAKE-001 còn 99 chiếc.", evidence)
    assert expected in text and "DEMO-AO-01-S" in text
    assert "FAKE" not in text and "99 chiếc" not in text
    assert report["status"] == "replaced"


def test_non_catalog_policy_is_outside_price_guard():
    answer = "Miễn phí vận chuyển từ 500k."
    assert verify_catalog_answer(answer, {"answer_context": {"verified_policy": answer}})[0] == answer


def test_replaced_answer_is_not_counted_as_llm_generation(monkeypatch):
    from services.agentic_rag import AgenticRAGEngine
    from evaluation.run_generation_eval import answer_provenance, summarize_answer_sources
    engine = AgenticRAGEngine()
    engine.client = object()
    engine._analyze_request = Mock(return_value={"intent": "product_search"})
    engine._fulfill_request = Mock(return_value=search_evidence())
    engine._generate_answer = Mock(return_value="Giá chỉ 199k.")
    reply = engine.chat_with_agent("Tìm áo cotton")
    trace = reply["rag_trace"]
    assert "399.000đ" in reply["answer"] and "199k" not in reply["answer"]
    assert trace["generation_mode"] == "verified_template"
    assert trace["gemini"]["status"] == "called"
    assert trace["answer_verification"]["status"] == "replaced"
    assert reply["recommended_products"] == search_evidence()["products"]
    provenance = answer_provenance("auto", trace, False)
    assert provenance["answer_source"] == "rules_fallback"
    assert provenance["llm_attempted"] and not provenance["llm_failed"]
    summary = summarize_answer_sources([{"generation_done": True, **provenance}])
    assert summary["llm_answers"] == 0 and summary["verified_template_answers"] == 1
