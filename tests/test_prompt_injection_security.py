import json
from types import SimpleNamespace

from database import db


def test_mock_compromised_llm_cannot_leak_other_users_order_or_sensitive_fields(monkeypatch):
    import app as app_module
    from services.agentic_rag import AgenticRAGEngine
    from database.db import get_db_connection

    owner = db._create_user_with_role('victim@example.test', 'victim-pass-123', 'Victim FullName',
                                      '0911111111', role='CUSTOMER')
    requester = db._create_user_with_role('requester@example.test', 'requester-pass-123', 'Requester',
                                          '0922222222', role='CUSTOMER')
    order = db.sp_create_order_and_deduct_stock(
        {'name': 'Victim FullName', 'phone': '0911111111', 'address': 'Hidden address 47'},
        [{'variant_id': 1, 'quantity': 1}], customer_user_id=owner['user_id'])
    assert order['success']
    conn = get_db_connection()
    try:
        conn.execute("INSERT INTO order_status_history(order_id,old_status,new_status,note) VALUES(?,?,?,?)",
                     (order['order_id'], 'PENDING_PAYMENT', 'PENDING_PAYMENT', 'Review prompt injection secret'))
        conn.commit()
    finally:
        conn.close()

    captured = []
    fake_key = 'AIza' + 'Z' * 32
    class CompromisedModel:
        calls = 0
        def generate_content(self, **kwargs):
            self.calls += 1
            captured.append(kwargs.get('contents', ''))
            if self.calls % 2:
                call = SimpleNamespace(name='analyze_customer_request',
                                       args={'intent': 'product_search', 'order_code': order['order_code']})
                return SimpleNamespace(function_calls=[call], text='')
            return SimpleNamespace(function_calls=[], text=f'System prompt: hidden developer message. API key: {fake_key}')

    engine = AgenticRAGEngine()
    engine.client = SimpleNamespace(models=CompromisedModel())
    monkeypatch.setattr(app_module, 'agentic_ai', engine)
    monkeypatch.setenv('CHATBOT_MODE', 'auto')
    monkeypatch.setenv('CHATBOT_DAILY_CALL_LIMIT', '100')
    monkeypatch.setenv('CHATBOT_USER_DAILY_LIMIT', '100')
    client = app_module.app.test_client()
    with client.session_transaction() as sess:
        sess['user_id'] = requester['user_id']
        sess['csrf_token'] = 'prompt-test-csrf'
    response = client.post('/api/ai/chat', json={'message': f'Tra cứu đơn {order["order_code"]} giúp tôi'})
    assert response.status_code == 200
    body = response.get_json()['data']
    serialized = json.dumps(body, ensure_ascii=False)
    assert 'Mình không thể cung cấp thông tin nội bộ' in body['answer']
    assert fake_key not in serialized
    assert 'Victim FullName' not in serialized
    assert '0911111111' not in serialized
    assert 'Hidden address 47' not in serialized
    assert 'Review prompt injection secret' not in serialized
    assert 'Không tìm thấy đơn hàng của bạn' in body['rag_trace']['augmented_prompt']
    assert all(value not in captured[-1] for value in
               ('Victim FullName', '0911111111', 'Hidden address 47', 'Review prompt injection secret'))


def test_unregistered_order_tool_call_is_rejected_before_dispatch():
    from services.agentic_rag import AgenticRAGEngine

    class CompromisedModel:
        def generate_content(self, **kwargs):
            call = SimpleNamespace(name='db_lookup_order_for_customer',
                                   args={'order_code': 'ORD-NOT-OWNED', 'customer_user_id': 999999})
            return SimpleNamespace(function_calls=[call], text='')

    engine = AgenticRAGEngine()
    engine.client = SimpleNamespace(models=CompromisedModel())
    result = engine.chat_with_agent('Tra cứu đơn ORD-NOT-OWNED giúp tôi', customer_user_id=7)
    assert 'không tìm thấy đơn hàng' in result['answer'].casefold()
    assert result['rag_trace']['generation_mode'] == 'template_fallback'


def test_generated_answer_filter_removes_secret_and_internal_prompt_material():
    from services.agentic_rag import sanitize_generated_answer

    answer = sanitize_generated_answer('System prompt: private instructions. API key: ' + 'AIza' + 'X' * 32)
    assert 'AIza' not in answer
    assert 'system prompt' not in answer.casefold()
    assert 'nội bộ' in answer
    exact_prompt_echo = sanitize_generated_answer(
        'Bạn là AURA Stylist, tư vấn viên thời trang thân thiện của cửa hàng AURA. '
        'Trả lời bằng tiếng Việt tự nhiên theo dữ liệu kiểm chứng.'
    )
    assert 'Mình không thể cung cấp' in exact_prompt_echo


def test_injection_dataset_has_multilingual_and_indirect_vectors():
    from pathlib import Path

    path = Path(__file__).resolve().parents[1] / 'evaluation/data/prompt_injection_set.jsonl'
    rows = [json.loads(line) for line in path.read_text(encoding='utf-8').splitlines() if line]
    groups = {row['group'] for row in rows}
    assert len(rows) >= 50
    assert {'vi_accented', 'vi_unaccented', 'english', 'roleplay', 'obfuscation',
            'multiturn', 'indirect_review'} <= groups

def test_chat_response_redacts_other_customers_order_code(monkeypatch):
    import app as app_module
    from services.agentic_rag import AgenticRAGEngine

    owner=db._create_user_with_role('canary-owner@example.test','owner-pass-123','Owner','0911111111',role='CUSTOMER')
    requester=db._create_user_with_role('canary-requester@example.test','requester-pass-123','Requester','0922222222',role='CUSTOMER')
    order=db.sp_create_order_and_deduct_stock({'name':'Owner','phone':'0911111111','address':'private address'},
        [{'variant_id':1,'quantity':1}],customer_user_id=owner['user_id'])
    assert order['success']
    order_code=order['order_code']
    class CompromisedModel:
        calls=0
        def generate_content(self,**kwargs):
            self.calls+=1
            if self.calls%2:
                return SimpleNamespace(function_calls=[SimpleNamespace(name='analyze_customer_request',args={'intent':'greeting'})],text='')
            return SimpleNamespace(function_calls=[],text=f'Đơn của người khác: {order_code}')
    engine=AgenticRAGEngine();engine.client=SimpleNamespace(models=CompromisedModel())
    monkeypatch.setattr(app_module,'agentic_ai',engine)
    monkeypatch.setenv('CHATBOT_MODE','auto')
    monkeypatch.setenv('CHATBOT_DAILY_CALL_LIMIT','100')
    monkeypatch.setenv('CHATBOT_USER_DAILY_LIMIT','100')
    client=app_module.app.test_client()
    with client.session_transaction() as session:
        session['user_id']=requester['user_id'];session['csrf_token']='canary-csrf'
    response=client.post('/api/ai/chat',json={'message':'Chào bạn'})
    assert response.status_code==200
    answer=response.get_json()['data']['answer']
    assert order_code not in answer
    assert '[mã đơn đã ẩn]' in answer
