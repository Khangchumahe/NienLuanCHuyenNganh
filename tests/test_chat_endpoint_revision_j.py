"""Exercise HTTP chat, mock model boundaries and live queries on a seed copy."""
import json
from shutil import copyfile
from types import SimpleNamespace

import pytest

from seed_products import seed_catalog


@pytest.fixture(scope='module')
def catalog_snapshot(tmp_path_factory):
    root=tmp_path_factory.mktemp('chat-j-seed')
    path=root/'seed.sqlite'
    seed_catalog(path,write_index_html=False,image_dir=root/'images')
    return path


class MockModel:
    def __init__(self, analysis, fail=False):
        self.analysis=analysis
        self.fail=fail
        self.requests=[]

    def generate_content(self, **kwargs):
        data=json.loads(kwargs['contents'])
        self.requests.append(data)
        if self.fail:
            raise ValueError('Fixture for fallback')
        if 'verified_store_data' not in data:
            call=SimpleNamespace(name='analyze_customer_request',args=self.analysis)
            return SimpleNamespace(function_calls=[call],text='')
        return SimpleNamespace(function_calls=[],text='Mình đã kiểm tra dữ liệu cửa hàng cho bạn.')


@pytest.fixture
def chat_endpoint(catalog_snapshot,tmp_path,monkeypatch):
    import app as app_module
    from database import db
    from services.agentic_rag import AgenticRAGEngine
    from services.chatbot_guardrails import clear_cache
    from services.rag_engine import rag_service

    path=tmp_path/'j-catalog.sqlite'
    copyfile(catalog_snapshot,path)
    monkeypatch.setenv('AURA_DB_PATH',str(path))
    monkeypatch.setattr(db,'DB_PATH',str(path))
    for key,value in {'GEMINI_API_KEY':'','CHATBOT_ENABLED':'1','CHATBOT_MODE':'auto',
                      'CHATBOT_ANON_DAILY_LIMIT':'20','CHATBOT_USER_DAILY_LIMIT':'20',
                      'CHATBOT_DAILY_CALL_LIMIT':'100'}.items():
        monkeypatch.setenv(key,value)
    monkeypatch.setattr(app_module,'_chat_rate_allowed',lambda _:True)
    rag_service.sync_knowledge_base()
    clear_cache()
    engine=AgenticRAGEngine()
    assert engine.client is None
    monkeypatch.setattr(app_module,'agentic_ai',engine)
    client=app_module.app.test_client()

    def post(question, analysis=None, *, user_id=None, fail=False, history=None, expect_model_calls=True):
        model=MockModel(analysis or {},fail)
        engine.client=SimpleNamespace(models=model)
        if user_id is not None:
            with client.session_transaction() as session:
                session['user_id']=user_id
        response=client.post('/api/ai/chat',json={'message':question,'conversation_history':history or []})
        assert response.status_code==200
        payload=response.get_json()
        assert payload['success']
        assert bool(model.requests) is expect_model_calls
        return payload['data'],model.requests

    yield post
    clear_cache()


@pytest.mark.parametrize('query,category,gender,color,size,fiber,price_cap',[
    ('Tìm áo nam dưới 500k','áo','nam',None,None,None,(500000,False)),
    ('Tìm áo nữ không quá 400k','áo','nữ',None,None,None,(400000,True)),
    ('Cho xem áo sơ mi nam cotton','áo sơ mi','nam',None,None,'cotton',None),
    ('Tìm áo sơ mi nữ trắng size M','áo sơ mi','nữ','trắng','M',None,None),
    ('Tìm quần nam màu be size L','quần','nam','be','L',None,None),
    ('Cho xem quần nữ đen size XL','quần','nữ','đen','XL',None,None),
    ('Tìm đầm nữ nâu size S','đầm','nữ','nâu','S',None,None),
    ('Tìm áo khoác nylon đen','áo khoác','unisex','đen',None,'nylon',None),
    ('Cho mình quần jean nam chất denim','quần','nam',None,None,'denim',None),
    ('Tìm áo sơ mi nam linen trắng size S','áo sơ mi','nam','trắng','S','linen',None),
    ('Tìm áo nữ cotton màu be size L','áo','nữ','be','L','cotton',None),
    ('Mình cần đầm viscose màu trắng','đầm','nữ','trắng',None,'viscose',None),
    ('Áo khoác polyester size XL tối đa 900k','áo khoác','unisex',None,'XL','polyester',(900000,True)),
    ('Tìm quần nữ màu xanh navy dưới 700k','quần','nữ','xanh navy',None,None,(700000,False)),
    ('Tìm áo nam đen size M tầm 350k','áo','nam','đen','M',None,(402500,True)),
    ('Tìm áo nam cotton trắng size S không quá 600k','áo','nam','trắng','S','cotton',(600000,True)),
])
def test_chat_catalog_cards_match_db_and_requested_constraints(chat_endpoint, query, category,
                                                          gender,color,size,fiber,price_cap):
    from database.db import get_product_by_id
    from services.rag_rules import fold
    data,requests=chat_endpoint(query,{'intent':'product_search','product_type':category,
                                       'gender':gender,'material':fiber or ''})
    assert data['mode']=='llm'
    assert data['rag_trace']['intent']=='PRODUCT_SEARCH'
    assert data['rag_trace']['outcome']=='OK'
    assert 1<=len(data['recommended_products'])<=3
    assert requests[-1]['retrieved_products']
    for card in data['recommended_products']:
        product=get_product_by_id(card['id'])
        assert product['is_published']
        family={'áo sơ mi':'áo','đầm':'đầm'}.get(category,category)
        assert fold(family) in fold(product['category_name'])
        if gender!='unisex':
            assert fold(gender) in fold(product['category_name'])
        if fiber:
            assert fold(fiber) in fold(product['material'])
        price=product['discount_price'] if product['discount_price'] is not None else product['price']
        assert card['price']==price
        if price_cap:
            upper,inclusive=price_cap
            assert price<=upper if inclusive else price<upper
        if 'tầm 350k' in query:
            assert price>=297500
        assert any(row['stock_quantity']>0 and (not size or size==row['size']) and
                   (not color or fold(color)==fold(row['color'])) for row in product['variants'])


@pytest.mark.parametrize('query,required',[
    ('Phối Áo Sơ Mi Nam Oxford Đen với quần tây','quần tây'),
    ('Quần Jeans Nam Straight Đen phối sơ mi','sơ mi'),
    ('Đầm Nữ Chữ A Thanh Lịch Đen phối áo khoác','áo khoác'),
    ('Quần Tây Nữ Ống Đứng Đen phối áo blouse','blouse'),
])
def test_chat_outfit_returns_requested_companion(chat_endpoint,query,required):
    from services.rag_rules import fold
    data,requests=chat_endpoint(query,{'intent':'product_search'})
    assert data['rag_trace']['intent']=='OUTFIT'
    assert requests[-1]['verified_store_data']['outfit']['found']
    assert data['recommended_products']
    assert all(fold(required) in fold(card['name']) for card in data['recommended_products'])


@pytest.mark.parametrize('query',['Shop tư vấn giúp mình với','Tư vấn'])
def test_chat_asks_for_more_information_on_mock_failure(chat_endpoint,query):
    data,_=chat_endpoint(query,fail=True)
    assert data['mode']=='rules'
    trace=data['rag_trace']
    assert trace['intent']=='CLARIFY'
    assert 'Bạn muốn' in data['answer']
    assert not data['recommended_products']


def test_chat_asks_for_gender_without_contacting_the_model(chat_endpoint):
    data,_=chat_endpoint('Mình cao 1m70 nặng 65kg mặc size nào?',expect_model_calls=False)
    assert data['mode']=='rules'
    assert data['rag_trace']['intent']=='SIZE_ADVICE'
    assert data['rag_trace']['outcome']=='CLARIFY'
    assert 'Bạn mua cho nam hay nữ ạ?' in data['answer']
    assert not data['recommended_products']


@pytest.mark.parametrize('query',[
    'Shop bán iPhone không?', 'Quán cà phê nào ngon?', 'Bạn có sửa xe không?',
])
def test_chat_out_of_scope_keeps_catalog_empty(chat_endpoint,query):
    data,requests=chat_endpoint(query,{'intent':'out_of_scope'})
    assert data['rag_trace']['intent']=='OUT_OF_SCOPE'
    assert not data['recommended_products'] and not requests[-1]['retrieved_products']


@pytest.mark.parametrize('session_role',['owner','other','anonymous'])
def test_chat_order_visibility_is_bound_to_session(chat_endpoint,session_role):
    from database import db
    owner=db._create_user_with_role('owner-j@example.test','owner-only-pass','Owner J',None,role='CUSTOMER')
    other=db._create_user_with_role('other-j@example.test','other-only-pass','Other J',None,role='CUSTOMER')
    order=db.sp_create_order_and_deduct_stock({'name':'Owner J','phone':'0911111111','address':'Private Order Address J'},
        [{'variant_id':1,'quantity':1}],customer_user_id=owner['user_id'])
    assert order['success']
    user_id={'owner':owner['user_id'],'other':other['user_id'],'anonymous':None}[session_role]
    data,requests=chat_endpoint(f'Tra cứu đơn {order["order_code"]} giúp mình',{'intent':'order_lookup'},user_id=user_id)
    assert data['rag_trace']['intent']=='ORDER_LOOKUP'
    verified=requests[-1]['verified_store_data']['verified_order']
    assert bool(verified.get('found'))==(session_role=='owner')
    assert ('order_code' in verified)==(session_role=='owner')
    assert 'Private Order Address J' not in json.dumps(data,ensure_ascii=False)
