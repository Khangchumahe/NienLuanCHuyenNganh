"""Critical regression checks for previously reviewed backend changes."""
import hashlib
import hmac
import json

import pytest

from database.db import (
    create_user, expire_pending_orders, get_db_connection,
    sp_create_order_and_deduct_stock, sp_process_payment_webhook,
)


def _customer_client(email):
    from app import app
    created = create_user(email, 'secure-password-123', 'Regression Customer', '0912345678')
    assert created['success']
    client = app.test_client()
    with client.session_transaction() as session:
        session['user_id'] = created['user_id']
        session['csrf_token'] = 'csrf-regression'
    return client, created['user_id']


def _checkout(client, variant_id, address='12 Duong A, Can Tho'):
    return client.post('/api/customer/checkout', json={
        'phone': '0912345678', 'address': address,
        'items': [{'variant_id': variant_id, 'quantity': 1}],
    }, headers={'X-CSRF-Token': 'csrf-regression'})


def _variant_id_and_stock():
    conn = get_db_connection()
    try:
        row = conn.execute('SELECT id,stock_quantity FROM product_variants ORDER BY id LIMIT 1').fetchone()
        return row['id'], row['stock_quantity']
    finally:
        conn.close()


def _inventory_change_count(variant_id):
    conn = get_db_connection()
    try:
        return conn.execute('SELECT COUNT(*) FROM inventory_logs WHERE variant_id=?', (variant_id,)).fetchone()[0]
    finally:
        conn.close()


def test_simulation_callback_reads_runtime_environment_and_preserves_pending_order(monkeypatch):
    from app import app
    client, user_id = _customer_client('critical-sim@example.test')
    variant_id, _ = _variant_id_and_stock()
    order = sp_create_order_and_deduct_stock(
        {'name': 'Regression Customer', 'phone': '0912345678', 'address': '12 Duong A'},
        [{'variant_id': variant_id, 'quantity': 1}], 'VIRTUAL_SANDBOX', customer_user_id=user_id)
    monkeypatch.setenv('APP_ENV', 'production')
    monkeypatch.delenv('ALLOW_PAYMENT_SIMULATION', raising=False)
    payload = {'transaction_code': order['transaction_code'], 'amount': order['total_amount'],
               'status': 'SUCCESS', 'checksum': __import__('services.payment_service', fromlist=['generate_checksum']).generate_checksum(order['transaction_code'], order['total_amount'])}
    denied = client.post('/api/payment/simulate-callback', json=payload,
                         headers={'X-CSRF-Token': 'csrf-regression'})
    assert denied.status_code == 403
    conn = get_db_connection()
    try:
        assert conn.execute('SELECT status FROM orders WHERE id=?', (order['order_id'],)).fetchone()[0] == 'PENDING_PAYMENT'
    finally:
        conn.close()
    monkeypatch.setenv('ALLOW_PAYMENT_SIMULATION', '1')
    accepted = client.post('/api/payment/simulate-callback', json=payload,
                           headers={'X-CSRF-Token': 'csrf-regression'})
    assert accepted.status_code == 200
    assert accepted.get_json()['new_status'] == 'PAID'


def test_checkout_json_checksum_round_trip_and_tampered_amount(monkeypatch):
    monkeypatch.setenv('APP_ENV', 'development')
    monkeypatch.setenv('ALLOW_PAYMENT_SIMULATION', '1')
    client, _ = _customer_client('critical-checkout@example.test')
    variant_id, _ = _variant_id_and_stock()
    checkout = _checkout(client, variant_id)
    assert checkout.status_code == 201
    body = json.loads(json.dumps(checkout.get_json()))
    payload = {'transaction_code': body['transaction_code'], 'status': 'SUCCESS',
               'amount': body['total_amount'], 'checksum': body['checksum']}
    wrong = {**payload, 'amount': payload['amount'] + 1}
    assert client.post('/api/payment/simulate-callback', json=wrong,
                       headers={'X-CSRF-Token': 'csrf-regression'}).status_code == 403
    accepted = client.post('/api/payment/simulate-callback', json=payload,
                           headers={'X-CSRF-Token': 'csrf-regression'})
    assert accepted.status_code == 200


def test_customer_cancel_twice_restores_stock_and_inventory_log_once(monkeypatch):
    import app as app_module
    monkeypatch.setattr(app_module, '_sync_catalog_in_background', lambda reason: None)
    client, _ = _customer_client('critical-cancel@example.test')
    variant_id, stock_before = _variant_id_and_stock()
    logs_before = _inventory_change_count(variant_id)
    checkout = _checkout(client, variant_id)
    order_id = checkout.get_json()['order_id']
    url = f'/api/customer/orders/{order_id}/cancel'
    assert client.post(url, headers={'X-CSRF-Token': 'csrf-regression'}).status_code == 200
    assert client.post(url, headers={'X-CSRF-Token': 'csrf-regression'}).status_code == 409
    assert _variant_id_and_stock()[1] == stock_before
    assert _inventory_change_count(variant_id) == logs_before + 2  # one reserve, one restore


def test_fourth_pending_order_is_blocked_and_other_customer_has_independent_cap():
    first_client, first_id = _customer_client('critical-cap-a@example.test')
    second_client, _ = _customer_client('critical-cap-b@example.test')
    variant_id, _ = _variant_id_and_stock()
    assert all(_checkout(first_client, variant_id).status_code == 201 for _ in range(3))
    assert _checkout(first_client, variant_id).status_code == 409
    assert _checkout(second_client, variant_id).status_code == 201
    conn = get_db_connection()
    try:
        first_pending = conn.execute("SELECT COUNT(*) FROM orders o JOIN customer_order_links l ON l.order_id=o.id WHERE l.user_id=? AND o.status='PENDING_PAYMENT'", (first_id,)).fetchone()[0]
        assert first_pending == 3
    finally:
        conn.close()


def test_webhook_key2_mac_duplicate_and_paid_conflict():
    from app import app
    key = 'pytest-zalopay-key2'
    variant_id, _ = _variant_id_and_stock()
    user = create_user('critical-hook@example.test', 'secure-password-123', 'Hook Customer', '0912345678')
    order = sp_create_order_and_deduct_stock({'name': 'Hook Customer', 'phone': '0912345678', 'address': '12 Duong A'},
        [{'variant_id': variant_id, 'quantity': 1}], 'VIRTUAL_SANDBOX', customer_user_id=user['user_id'])
    client = app.test_client()
    data = json.dumps({'transaction_code': order['transaction_code'], 'status': 'SUCCESS'}, separators=(',', ':'))
    mac = hmac.new(key.encode(), data.encode(), hashlib.sha256).hexdigest()
    assert client.post('/api/payment/zalopay/webhook', json={'data': data}).status_code == 400
    assert client.post('/api/payment/zalopay/webhook', json={'data': data, 'mac': 'bad'}).status_code == 403
    accepted = client.post('/api/payment/zalopay/webhook', json={'data': data, 'mac': mac})
    duplicate = client.post('/api/payment/zalopay/webhook', json={'data': data, 'mac': mac})
    assert accepted.status_code == duplicate.status_code == 200
    assert duplicate.get_json()['duplicate'] is True
    cancel_data = json.dumps({'transaction_code': order['transaction_code'], 'status': 'CANCELLED'}, separators=(',', ':'))
    cancel_mac = hmac.new(key.encode(), cancel_data.encode(), hashlib.sha256).hexdigest()
    conflict = client.post('/api/payment/zalopay/webhook', json={'data': cancel_data, 'mac': cancel_mac})
    assert conflict.status_code == 409
    assert conflict.get_json()['error_code'] == 'CONFLICTING_STATUS'


def test_admin_paid_cancel_refunds_and_restores_stock_once(monkeypatch):
    import app as app_module
    monkeypatch.setattr(app_module, '_sync_catalog_in_background', lambda reason: None)
    from app import app
    admin = create_user('critical-admin@example.test', 'secure-password-123', 'Regression Admin')
    conn = get_db_connection()
    try:
        conn.execute("UPDATE users SET role='ADMIN' WHERE id=?", (admin['user_id'],))
        conn.commit()
    finally:
        conn.close()
    variant_id, stock_before = _variant_id_and_stock()
    customer = create_user('critical-paid@example.test', 'secure-password-123', 'Paid Customer', '0912345678')
    order = sp_create_order_and_deduct_stock({'name': 'Paid Customer', 'phone': '0912345678', 'address': '12 Duong A'},
        [{'variant_id': variant_id, 'quantity': 1}], 'VIRTUAL_SANDBOX', customer_user_id=customer['user_id'])
    assert sp_process_payment_webhook(order['transaction_code'], 'SUCCESS', customer_user_id=customer['user_id'])['success']
    client = app.test_client()
    with client.session_transaction() as session:
        session['user_id'] = admin['user_id']
        session['csrf_token'] = 'admin-csrf'
    response = client.patch(f"/api/admin/orders/{order['order_id']}/status", json={'status': 'CANCELLED'}, headers={'X-CSRF-Token': 'admin-csrf'})
    again = client.patch(f"/api/admin/orders/{order['order_id']}/status", json={'status': 'CANCELLED'}, headers={'X-CSRF-Token': 'admin-csrf'})
    assert response.status_code == 200 and again.status_code == 409
    assert _variant_id_and_stock()[1] == stock_before
    conn = get_db_connection()
    try:
        assert conn.execute('SELECT status FROM payments WHERE order_id=?', (order['order_id'],)).fetchone()[0] == 'REFUNDED'
    finally:
        conn.close()


def test_expiry_reconciles_order_once_and_get_read_routes_do_not_expire(monkeypatch):
    import database.db as db_module
    import app as app_module
    client, user_id = _customer_client('critical-expiry@example.test')
    variant_id, stock_before = _variant_id_and_stock()
    order = sp_create_order_and_deduct_stock({'name': 'Expiry Customer', 'phone': '0912345678', 'address': '12 Duong A'},
        [{'variant_id': variant_id, 'quantity': 1}], 'VIRTUAL_SANDBOX', customer_user_id=user_id)
    conn = get_db_connection()
    try:
        conn.execute("UPDATE orders SET created_at='2000-01-01 00:00:00' WHERE id=?", (order['order_id'],))
        conn.commit()
    finally:
        conn.close()
    real_expire = db_module.expire_pending_orders
    monkeypatch.setattr(db_module, 'expire_pending_orders', lambda *args, **kwargs: (_ for _ in ()).throw(AssertionError('read route called expiry')))
    for path in ('/api/products', '/api/products/1', '/api/admin/orders', '/api/admin/stats'):
        client.get(path)
    monkeypatch.setattr(db_module, 'expire_pending_orders', real_expire)
    # Run the actual expiry sweep after assigning a deterministic old timestamp.
    assert real_expire() == 1
    assert real_expire() == 0
    assert _variant_id_and_stock()[1] == stock_before

