from pathlib import Path
import json
import pytest
from seed_products import seed_catalog


def test_retrieval_v2_uses_raw_questions_and_independent_label_fields():
    root=Path(__file__).resolve().parents[1]
    path=root/'evaluation/data/retrieval_set_v2.jsonl'
    rows=[json.loads(line) for line in path.read_text(encoding='utf-8').splitlines() if line]
    assert len(rows)>=60
    assert all({'category','budget','color','size','material','in_stock'} <= set(row['labels']) for row in rows)
    assert all('relevant_ids' in row and row['reviewed_by'] is None for row in rows)
    assert any(any(ch in row['question'] for ch in 'àáảãạăắằẳẵặâấầẩẫậèé') for row in rows)
    assert any(not any(ch in row['question'] for ch in 'àáảãạăắằẳẵặâấầẩẫậèé') for row in rows)
    assert any('500k' in row['question'].lower() for row in rows)
    assert any(sum(row['labels'].get(key) not in (None,False,[]) for key in ('category','budget','color','size','material'))>=2 for row in rows)


def test_retrieval_v2_has_distinct_outfit_task_and_soft_intent_labels():
    root=Path(__file__).resolve().parents[1]
    rows=[json.loads(line) for line in (root/'evaluation/data/retrieval_set_v2.jsonl').read_text(encoding='utf-8').splitlines() if line]
    by_group={g:sum(row['group']==g for row in rows) for g in {row['group'] for row in rows}}
    assert len(rows)>=120 and all(n>=20 for n in by_group.values())
    outfit=[row for row in rows if row['group']=='outfit']
    assert len(outfit)==20
    assert all(row.get('base_product_id') and row['labels'].get('complement_categories') for row in outfit)
    assert all(row['labels'].get('soft_intent') is not None for row in rows)
    assert any(row['labels'].get('style') for row in outfit)


@pytest.mark.parametrize('question',[
    'Áo khoác nhẹ mặc hằng ngày', 'áo đi làm công sở', 'đồ casual dạo phố',
    'đầm thanh lịch dự tiệc', 'áo thể thao đi chơi xa', 'ao cong so nhe',
])
def test_soft_intent_tags_style_and_occasion_without_hard_style_label(question):
    from evaluation.build_retrieval_set_v2 import has_soft_intent
    assert has_soft_intent(question)


@pytest.fixture
def rules_seed_db(tmp_path, monkeypatch):
    path=tmp_path/'rules-seed.sqlite'
    seed_catalog(path,write_index_html=False,image_dir=tmp_path/'images')
    import database.db as db
    monkeypatch.setattr(db,'DB_PATH',str(path))
    return path


@pytest.mark.parametrize('question',[
    'linen trắng size M còn hàng',
    'quần jeans casual size XL',
])
def test_rules_retriever_regressions_for_queries_previously_returning_empty(rules_seed_db,question):
    from services.agentic_tools import db_search_products_from_rules
    result=db_search_products_from_rules(question,limit=25)
    assert result['status']=='OK'
    assert result['products'],question


def test_metric_recall_and_r_precision_use_their_distinct_cutoffs():
    from evaluation.run_retrieval_eval import score
    result5=score([1,2,3,4,5,6],[6,7],6)
    result_r=score([1,2,3,4,5,6],[6,7],2)
    assert result5['recall']==0.5
    assert result_r['precision']==0.0


@pytest.mark.parametrize(('question','expected'),[
    ('ao mau trang size M','trắng'),('Quần đen size XL còn nhé','đen'),
    ('Đầm trắng size S','trắng'),('Linen trắng size M còn hàng','trắng'),
    ('Áo khoác polyester đen size L dưới 800k','đen'),
    ('Quần denim trắng size M giá dưới 700k','trắng'),
    ('Đầm viscose nâu size L dưới 900k','nâu'),
    ('Ao cotton mau trang size S duoi 500k','trắng'),
    ('Quần nữ cotton be size M, không quá 650 nghìn','be'),
    ('Áo khoác đen size XL tối đa 1 triệu','đen'),
])
def test_color_parser_handles_legacy_missing_color_phrases(question,expected):
    from services.rag_rules import query_constraints
    assert query_constraints(question)['color']==expected


def test_material_synonyms_are_canonical_and_do_not_add_unrequested_materials():
    from services.rag_rules import requested_fabrics,query_constraints
    assert requested_fabrics('denim hoặc jeans')==['denim']
    assert requested_fabrics('quần chất bò')==['denim']
    assert requested_fabrics('áo đũi hoặc linen')==['linen']
    assert requested_fabrics('áo thun size M')==[]
    assert query_constraints('Tìm áo sơ mi cho mình')['color']==''
    assert query_constraints('ao nam duoi 500k')['max_price']==500000
    assert query_constraints('Mình có khoảng 350 nghìn, tìm áo nhé')['max_price']==350000
    from services.rag_rules import detect_category_hint
    assert detect_category_hint('cotton shirt dưới 300k')=='áo'


@pytest.mark.parametrize(('question','expected'),[
    ('Đen áo sơ mi size M','đen'),
    ('Xanh navy quần jeans size L','xanh navy'),
    ('Trắng kem áo khoác','be'),
    ('Áo trắng kem size S','be'),
])
def test_color_parser_handles_leading_and_compound_color_aliases(question,expected):
    from services.rag_rules import query_constraints
    assert query_constraints(question)['color']==expected


def test_leading_color_requires_catalog_context_to_avoid_false_positive():
    from services.rag_rules import query_constraints
    assert query_constraints('đen thật, hôm nay đi chơi')["color"]==''


def test_catalog_material_composition_aliases_remain_canonical():
    from services.rag_rules import requested_fabrics
    assert requested_fabrics('Denim pha elastane')==['denim','spandex']
    assert requested_fabrics('Polyester pha viscose')==['polyester','viscose']
    assert requested_fabrics('Linen pha cotton')==['linen','cotton']

def test_bootstrap_interval_is_seeded_and_returns_bounds():
    from evaluation.run_retrieval_eval import bootstrap_ci
    first=bootstrap_ci([0.0,1.0,1.0,0.0],seed=17,replicates=500)
    second=bootstrap_ci([0.0,1.0,1.0,0.0],seed=17,replicates=500)
    assert first==second
    assert 0<=first['low']<=first['high']<=1


def test_metric_intervals_use_wilson_for_rates_and_bootstrap_for_mrr():
    from evaluation.run_retrieval_eval import _mean_ci
    assert 'wilson_95pct' in _mean_ci([1.0,0.0,1.0],'hit@5')
    assert 'bootstrap_95pct' in _mean_ci([1.0,0.0,1.0],'mrr')


def test_catalog_retriever_can_return_five_ranked_products(rules_seed_db):
    from services.agentic_tools import db_search_products
    result=db_search_products(category='áo',limit=5)
    assert result['status']=='OK'
    assert 1<=len(result['products'])<=5
