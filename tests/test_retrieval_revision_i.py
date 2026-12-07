import json
from pathlib import Path

import pytest

from seed_products import seed_catalog

DATA = Path(__file__).resolve().parents[1] / 'evaluation/data/retrieval_set_v3.jsonl'


def sample(number):
    return next(row for row in map(json.loads, DATA.read_text(encoding='utf-8').splitlines())
                if row['id'] == f'retrieval-v2-{number:03}')


@pytest.fixture(scope='module')
def seed_path(tmp_path_factory):
    root = tmp_path_factory.mktemp('aura-test-i')
    path = root / 'catalog.sqlite'
    seed_catalog(path, write_index_html=False, image_dir=root/'images')
    return path


@pytest.fixture
def catalog(seed_path, monkeypatch):
    import database.db as db
    monkeypatch.setenv('AURA_DB_PATH',str(seed_path))
    monkeypatch.setattr(db,'DB_PATH',str(seed_path))
    return db


@pytest.mark.parametrize('number',[11,15,16,17,25,48,51,58,67,75,77])
def test_structured_catalog_search_does_not_ask_again_for_existing_matches(catalog, number):
    from services.agentic_tools import db_search_products_from_rules
    row = sample(number)
    result = db_search_products_from_rules(row['question'])
    assert result['status'] == 'OK'
    assert {p['id'] for p in result['products']} <= set(row['relevant_ids'])


@pytest.mark.parametrize(('question','expected'),[
    ('áo dưới 500k',(None,500000,True)),
    ('áo không quá 500k',(None,500000,False)),
    ('áo tối đa 500k',(None,500000,False)),
    ('ao tam 500k',(425000,575000,False)),
    ('khoảng 500k đổ lại',(None,500000,False)),
])
def test_price_operators(question,expected):
    from services.rag_rules import query_constraints
    rules = query_constraints(question)
    assert tuple(rules[k] for k in ('price_lower','price_upper','price_upper_exclusive')) == expected


def test_new_budget_overrides_old_bounds_as_a_single_constraint():
    from services.agentic_rag import _verified_arguments
    result = _verified_arguments('db_search_products',{},'Dưới 500k thôi',
                                 'Dưới 500k thôi. Mình cần áo khoảng 700k')
    assert (result['min_price'],result['max_price'],result['exclusive_price']) == (None,500000,True)


def test_search_and_independent_sql_distinguish_dresses_and_skirts(catalog):
    from services.agentic_tools import db_search_products_from_rules
    assert db_search_products_from_rules('Đầm nâu size M')['products']
    assert all('Chân Váy' not in p['name'] for p in db_search_products_from_rules('Đầm nâu size M')['products'])
    assert 95 not in sample(35)['relevant_ids']


@pytest.mark.parametrize('number',[101,107,114,116,117,118,119,120])
def test_outfits_respect_requested_companion_type(catalog,number):
    from services.agentic_tools import db_suggest_outfit, outfit_request_tail
    row = sample(number)
    result = db_suggest_outfit(row['labels']['base_product'],companion_request=outfit_request_tail(row['question']))
    assert result['found']
    assert {p['id'] for p in result['products']} <= set(row['relevant_ids'])


def test_mens_shirts_exclude_unisex_cardigans_for_explicit_mens_category(catalog):
    from services.agentic_tools import db_search_products_from_rules
    products = db_search_products_from_rules(sample(1)['question'],limit=100)['products']
    assert products
    assert all(p['category']=='Áo Nam' and not set(p['product_ids']) & set(range(71,76)) for p in products)


def test_outfit_occasion_ranks_matching_companions_ahead_without_changing_type(catalog):
    from services.agentic_tools import db_suggest_outfit
    row = sample(119)
    answer = db_suggest_outfit(row['labels']['base_product'],companion_request='áo công sở')
    assert answer['found']
    top = answer['products'][0]
    assert top['id'] in row['relevant_ids']
    assert 'công sở' in top['style'].casefold() or 'văn phòng' in top['style'].casefold()


def test_three_layers_use_entire_returned_list_and_exclude_undecided_from_action_score():
    from evaluation.run_retrieval_eval import decision_metrics
    rows = [{'id':'a','actual_action':'answer','expected_action':'answer','system_ranked_ids':[1,3,4],
             'relevant_ids':[1,2],'strict_relevant_ids':[2]},
            {'id':'b','actual_action':'clarify','expected_action':'answer'},
            {'id':'c','actual_action':'clarify','expected_action':'undecided'},
            {'id':'d','actual_action':'no_match','expected_action':'clarify'}]
    report = decision_metrics(rows)
    assert report['coverage']['mean'] == .25
    assert report['answered_precision']['mean'] == 1/3
    assert report['answered_recall']['mean'] == .5
    assert report['clarification'] == {'N_decided':3,'correct':0,'extra':1,'missing':1}
