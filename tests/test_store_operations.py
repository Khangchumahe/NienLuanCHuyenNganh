from concurrent.futures import ThreadPoolExecutor
from contextlib import closing

from io import BytesIO
import json

from database import db

HEADERS = {'X-CSRF-Token': 'store-test-token'}
PRODUCT_ID = 1
ADDRESS = {'label': 'Nhà', 'name': 'Nguyễn An', 'phone': '0901234567',
           'address': '12 đường Hai Bà Trưng', 'is_default': True}


def make_user(role, name):
    return db._create_user_with_role(f'{name}@example.test', 'test-password-2026', name,
                                     '0901234567', role=role)['user_id']


def session_for(user_id):
    from app import app

    client = app.test_client()
    with client.session_transaction() as session:
        session['user_id'] = user_id
        session['csrf_token'] = HEADERS['X-CSRF-Token']
    return client


def stock():
    with closing(db.get_db_connection()) as conn:
        return tuple(conn.execute("SELECT sku,stock_quantity FROM product_variants WHERE id=1").fetchone())


def test_address_default_and_isolation():
    customer = session_for(make_user('CUSTOMER', 'address-one'))
    stranger = session_for(make_user('CUSTOMER', 'address-two'))
    path = '/api/customer/addresses'
    first = customer.post(path, json=ADDRESS, headers=HEADERS)
    second = customer.post(path, json={**ADDRESS, 'label': 'Văn phòng'}, headers=HEADERS)
    assert first.status_code == second.status_code == 201
    endpoint = f"{path}/{second.json['id']}"
    rows = customer.get(path).json['addresses']
    assert [row['is_default'] for row in rows] == [1, 0]
    assert stranger.get(path).json['addresses'] == []
    assert stranger.put(endpoint, json=ADDRESS, headers=HEADERS).status_code == 404
    assert stranger.delete(endpoint, headers=HEADERS).status_code == 404
    assert customer.delete(endpoint, headers=HEADERS).status_code == 200
    assert customer.get(path).json['addresses'][0]['is_default'] == 1


def test_coupon_checkout_is_atomic_and_reports_discounted_sales():
    admin = session_for(make_user('ADMIN', 'sales-admin'))
    owner_id = make_user('CUSTOMER', 'sales-owner')
    customer = session_for(owner_id)
    endpoint = '/api/admin/coupons'
    coupon = {'code': 'Demo_10', 'kind': 'PERCENT', 'value': 10, 'minimum': 0,
              'usage_limit': 1, 'active': True}
    assert admin.post(endpoint, json=coupon, headers=HEADERS).status_code == 201
    assert admin.post(endpoint, json=coupon, headers=HEADERS).status_code == 409
    assert customer.post(endpoint, json=coupon, headers=HEADERS).status_code == 403
    payload = {'customer': ADDRESS, 'items': [{'variant_id': 1, 'quantity': 1}], 'coupon_code': 'demo_10'}
    checkout = '/api/customer/checkout'
    key = {**HEADERS, 'Idempotency-Key': 'checkout-test-key-0001'}
    before = stock()[1]
    with ThreadPoolExecutor(2) as executor:
        results = list(executor.map(
            lambda _: session_for(owner_id).post(checkout, json=payload, headers=key), range(2)))
    assert sorted(result.status_code for result in results) == [200, 201]
    order = results[0].json
    assert results[1].json['order_id'] == order['order_id']
    assert order['coupon_code'] == 'DEMO_10' and order['discount'] > 0
    assert stock()[1] == before - 1
    changed = {**payload, 'items': [{'variant_id': 1, 'quantity': 2}]}
    assert customer.post(checkout, json=changed, headers=key).status_code == 409
    exhausted = customer.post(checkout, json=payload, headers=HEADERS)
    assert exhausted.status_code == 400 and exhausted.json['error_code'] == 'INVALID_COUPON'
    assert stock()[1] == before - 1
    assert db.sp_process_payment_webhook(order['transaction_code'], 'SUCCESS', customer_user_id=owner_id)['success']
    detail = customer.get(f"/api/customer/orders/{order['order_id']}").json['order']
    assert detail['discount'] == order['discount']
    sales = admin.get('/api/admin/dashboard/sales?period=day').json
    assert sales['units'] == 1 and sales['days'][0]['revenue'] == order['total_amount']


def test_stock_receipt_rolls_back_on_unknown_sku_and_retries_safely():
    staff = session_for(make_user('STAFF', 'receiving'))
    sku, before = stock()
    endpoint = '/api/admin/stock-receipts'
    good = {'reference': 'PN-001', 'note': 'Lô áo', 'items': [{'sku': sku, 'quantity': 3}]}
    bad = {**good, 'items': [*good['items'], {'sku': 'NOT-FOUND', 'quantity': 1}]}
    assert staff.post(endpoint, json=bad, headers=HEADERS).status_code == 400
    assert stock()[1] == before
    saved = staff.post(endpoint, json=good, headers=HEADERS)
    assert saved.status_code == 201
    assert staff.post(endpoint, json=good, headers=HEADERS).json['id'] == saved.json['id']
    assert staff.post(endpoint, json={**good, 'note': 'khác'}, headers=HEADERS).status_code == 409
    assert stock()[1] == before + 3
    assert staff.get(endpoint).json['receipts'][0]['items'] == good['items']


def test_catalog_vectors_persist_and_discard_stale_product_text(monkeypatch):
    from services import catalog_vectors

    monkeypatch.setenv('AURA_EMBEDDING_MODEL', 'test-embedding')
    def ollama_response(request, *, timeout):
        assert request.full_url.endswith('/api/embed')
        payload = json.loads(request.data)
        assert payload['model'] == 'test-embedding'
        return BytesIO(json.dumps({'embeddings': [[1, 0] for _ in payload['input']]}).encode())

    monkeypatch.setattr(catalog_vectors, 'urlopen', ollama_response)
    assert catalog_vectors.sync_catalog_vectors() > 0
    assert catalog_vectors.semantic_scores('áo công sở', [PRODUCT_ID]) == {PRODUCT_ID: 1.0}
    with closing(db.get_db_connection()) as conn, conn:
        conn.execute("UPDATE products SET description='Mô tả mới' WHERE id=?", (PRODUCT_ID,))
    assert catalog_vectors.semantic_scores('áo công sở', [PRODUCT_ID]) == {}
    assert catalog_vectors.sync_catalog_vectors() > 0
    assert catalog_vectors.semantic_scores('áo công sở', [PRODUCT_ID]) == {PRODUCT_ID: 1.0}
    with closing(db.get_db_connection()) as conn, conn:
        conn.execute("UPDATE products SET is_published=0 WHERE id=?", (PRODUCT_ID,))
    assert catalog_vectors.semantic_scores('áo công sở', [PRODUCT_ID]) == {}
