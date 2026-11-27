import json
from pathlib import Path


def test_retrieval_set_has_at_least_forty_sql_labelled_queries():
    path = Path(__file__).resolve().parents[1] / 'evaluation/data/retrieval_set.jsonl'
    rows = [json.loads(line) for line in path.read_text(encoding='utf-8').splitlines() if line]
    assert len(rows) >= 40
    assert {row['group'] for row in rows} >= {'outfit', 'budget', 'material', 'color_size'}
    assert all(row['reviewed_by'] is None for row in rows)
    assert all(row['relevant_product_ids'] == row['expected_product_ids'] for row in rows)


def test_bootstrap_interval_is_seeded_and_returns_bounds():
    from evaluation.run_retrieval_eval import bootstrap_ci

    values = [0.0, 1.0, 1.0, 0.0]
    first = bootstrap_ci(values, seed=17, replicates=500)
    second = bootstrap_ci(values, seed=17, replicates=500)
    assert first == second
    assert 0 <= first['low'] <= first['high'] <= 1


def test_catalog_retriever_can_return_five_ranked_products():
    from services.agentic_tools import db_search_products

    result = db_search_products(category='áo', limit=5)
    assert result['status'] == 'OK'
    assert 1 <= len(result['products']) <= 5
