import pytest

from evaluation import run_generation_eval as runner
from evaluation.provider_budget import ProviderBudget
from services.answer_verification import verify_catalog_answer


@pytest.mark.parametrize(("status", "quantity", "expected"), [
    ("IN_STOCK", 6, "còn 6 chiếc"),
    ("OUT_OF_STOCK", 0, "hết hàng"),
    ("NO_VARIANT", None, "Không có biến thể"),
    ("NO_MATCH", None, "Không có biến thể"),
])
def test_named_stock_render(status, quantity, expected):
    stock = {"status": status, "message": "Không có biến thể",
             "variants": [] if quantity is None else [
                 {"name": "Áo A", "color": "Đen", "size": "M", "stock_quantity": quantity}]}
    answer, report = verify_catalog_answer("Mẫu B còn 99 chiếc.",
                                           {"answer_context": {"verified_stock": stock}})
    assert expected in answer and "99" not in answer
    assert report["reasons"] == ["named_stock_template"]


@pytest.mark.parametrize("status", ["NO_MATCH", "OUT_OF_STOCK", "CLARIFY", "CLARIFY_GENDER"])
def test_empty_search_does_not_allow_invented_product_even_without_price(status):
    answer, report = verify_catalog_answer("Shop có áo B rất đẹp.",
        {"answer_context": {"verified_search": {"status": status, "products": []}}})
    assert "áo B" not in answer
    assert report["reasons"] == ["empty_catalog_template"]


def test_empty_outfit_does_not_invent_companion():
    answer, report = verify_catalog_answer("Có quần B phối cùng.",
        {"answer_context": {"outfit": {"found": False, "products": []}}})
    assert "chưa tìm được món phối" in answer
    assert report["status"] == "replaced"


def test_named_price_cannot_borrow_other_products_price():
    evidence = {"answer_context": {"verified_search": {"status": "OK", "products": [
        {"name": "Áo A", "price": 300000},
        {"name": "Áo B", "price": 400000},
    ]}}}
    wrong, report = verify_catalog_answer("• **Áo A**: 400k", evidence)
    assert report["reasons"] == ["misattributed_named_price"]
    assert "Áo A — 300.000đ" in wrong
    right = "1. Áo A: 300k\n2. Áo B: 400k"
    assert verify_catalog_answer(right, evidence)[0] == right


@pytest.mark.parametrize("enabled", [False, True])
def test_optional_template_judge_keeps_fallbacks_separate(tmp_path, monkeypatch, enabled):
    samples = [{"id": str(i), "group": "fixture", "question": f"Fixture {i}",
                "reference_answer": "Example", "expected_behavior": "answer"} for i in range(3)]
    traces = [
        {"generation_mode": "gemini_generated", "gemini": {"status": "called"}},
        {"generation_mode": "verified_template", "gemini": {"status": "called"},
         "answer_verification": {"status": "replaced", "reasons": ["named_stock_template"]}},
        {"generation_mode": "template_fallback", "gemini": {"status": "error"}},
    ]
    monkeypatch.setattr(runner, "generate_answer", lambda engine, sample, mode: {
        "answer": f"Response {sample['id']}", "rag_trace": traces[int(sample["id"])]})
    judged = []

    def judge(row, *args):
        judged.append(row["id"])
        row["judge_scores"] = dict.fromkeys(runner.METRICS, 0.5)

    monkeypatch.setattr(runner, "judge_one", judge)
    records, stop = runner.collect_samples(
        samples, mode="auto", judge="ollama", judge_model="fixture",
        golden_hash="fixture", engine=None, judges=(None, None, None),
        budget=ProviderBudget(None), record_path=tmp_path / "checkpoint.jsonl",
        cache_path=tmp_path / "cache.json", judge_verified_templates=enabled)
    assert stop is None
    assert judged == (["0", "1"] if enabled else ["0"])
    assert records[1]["answer_source"] == "rules_fallback"
    assert runner.is_verified_template(records[1])
    assert not records[2]["judge_scores"]
    assert runner.summarize_answer_sources(records)["verified_template_answers"] == 1


def test_resume_keeps_scored_verified_template(tmp_path, monkeypatch):
    from unittest.mock import Mock
    sample = {"id": "s", "group": "fixture", "question": "Fixture", "reference_answer": "Example",
              "expected_behavior": "answer"}
    generate = Mock(return_value={"answer": "Verified", "rag_trace": {
        "generation_mode": "verified_template", "gemini": {"status": "called"},
        "answer_verification": {"status": "replaced"}}})
    monkeypatch.setattr(runner, "generate_answer", generate)
    def judge(row, *args):
        row["judge_scores"] = dict.fromkeys(runner.METRICS, 0.5)
    monkeypatch.setattr(runner, "judge_one", judge)
    kwargs = dict(mode="auto", judge="ollama", judge_model="fixture", golden_hash="fixture",
                  engine=None, judges=(None, None, None), record_path=tmp_path / "checkpoint.jsonl",
                  cache_path=tmp_path / "cache.json", judge_verified_templates=True)
    first, _ = runner.collect_samples([sample], budget=ProviderBudget(None), **kwargs)
    resumed, _ = runner.collect_samples([sample], budget=ProviderBudget(None), resume=True, **kwargs)
    assert first == resumed and generate.call_count == 1
