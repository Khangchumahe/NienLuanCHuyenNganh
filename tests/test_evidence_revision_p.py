import json
from evaluation import run_generation_eval as runner
from evaluation.eval_utils import summarize_scores


def test_evidence_prefers_full_verified_json_over_ui_snippets():
    data = {"verified_search": {"products": [{"material": "Cotton", "size_guide": "M: 63kg", "price": 399000}]}}
    contexts = runner.evidence_contexts({"augmented_prompt": json.dumps(data), "retrieved_chunks": [{"snippet": "short"}]})
    assert [json.loads(context) for context in contexts] == [data]


def test_evidence_excludes_instructions_and_query_from_lexical_prompt():
    prompt = ("Do not score instructions\n=== DỮ LIỆU SẢN PHẨM TRÍCH XUẤT (RETRIEVED CONTEXT) ===\n"
              "[Tài liệu 1]:\nCotton\n=== CÂU HỎI CỦA KHÁCH HÀNG ===\nquestion")
    assert runner.evidence_contexts({"augmented_prompt": prompt}) == ["[Tài liệu 1]:\nCotton"]
    assert runner.evidence_contexts({"augmented_prompt": prompt.replace("[Tài liệu 1]:\nCotton", "Không có")}) == []


def test_evidence_extracts_only_tool_results():
    trace = [{"name": "stock", "args": {"query": "not evidence"}, "result": {"stock": 13}}]
    assert [json.loads(x) for x in runner.evidence_contexts({"augmented_prompt": json.dumps(trace)})] == [{"stock": 13}]


def test_summary_excludes_nonfinite_and_boolean_scores():
    assert summarize_scores([{"judge_scores": {"faithfulness": v}} for v in
                             (0.5, float("nan"), float("inf"), True)])["faithfulness"]["N"] == 1


def test_judge_signature_changes_with_embedding(monkeypatch):
    monkeypatch.setenv("EVAL_EMBEDDING_MODEL", "a")
    first = runner.evaluation_judge_signature("ollama", "judge")
    monkeypatch.setenv("EVAL_EMBEDDING_MODEL", "b")
    assert runner.evaluation_judge_signature("ollama", "judge") != first


def test_exact_sku_precedes_semantic_search(monkeypatch):
    from services import agentic_rag as rag
    monkeypatch.setattr(rag, "db_stock_by_sku", lambda sku: {"name": "Áo", "color": "Đen", "size": "S", "stock_quantity": 13})
    engine = rag.AgenticRAGEngine()
    evidence = engine._fulfill_request("SKU DEMO-AO-NAM-01-S: còn tồn kho không?", {"intent": "product_search"}, {}, None)
    assert evidence["intent"] == "STOCK_CHECK"
    assert evidence["outcome"] == "IN_STOCK"
    assert evidence["answer_context"]["verified_stock"]["variants"][0]["stock_quantity"] == 13
    assert evidence["products"] == []
    monkeypatch.setattr(rag, "db_stock_by_sku", lambda sku: None)
    evidence = engine._fulfill_request("SKU UNKNOWN-01: còn hàng không?", {"intent": "product_search"}, {}, None)
    assert evidence["outcome"] == "NO_MATCH" and evidence["products"] == []


def test_generic_outfit_does_not_treat_base_as_companion(tmp_path, monkeypatch):
    from seed_products import seed_catalog
    from database import db
    from services.agentic_tools import db_suggest_outfit, outfit_request_tail
    path = tmp_path / "seed.sqlite"
    seed_catalog(path, write_index_html=False, image_dir=tmp_path / "images")
    monkeypatch.setattr(db, "DB_PATH", str(path))
    name = "Áo Sơ Mi Nam Oxford Đen"
    result = db_suggest_outfit(name, companion_request=outfit_request_tail("Phối đồ với " + name))
    assert result["found"]
    assert all("Quần" in p["category"] for p in result["products"])
