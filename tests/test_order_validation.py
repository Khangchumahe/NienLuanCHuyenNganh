from services.order_validation import validate_checkout
from database.db import create_user, get_db_connection, sp_create_order_and_deduct_stock


def test_checkout_validation_merges_variant_lines_and_validates_phone():
    result, error = validate_checkout({
        'name': 'Nguyen Van A', 'phone': '0912345678', 'address': '12 Duong A, Can Tho',
        'payment_method': 'COD',
        'items': [{'variant_id': 1, 'quantity': 2}, {'variant_id': 1, 'quantity': 3}],
    })
    assert error is None
    assert result['items'] == [{'variant_id': 1, 'quantity': 5}]


def test_checkout_validation_rejects_invalid_phone_and_payment_method():
    base = {'name': 'Nguyen Van A', 'phone': '123', 'address': '12 Duong A', 'items': [{'variant_id': 1, 'quantity': 1}]}
    assert validate_checkout(base)[1] == 'Số điện thoại Việt Nam không hợp lệ.'
    base['phone'] = '0912345678'
    base['payment_method'] = 'UNKNOWN'
    assert validate_checkout(base)[1] == 'Phương thức thanh toán không hợp lệ.'


def test_customer_cancel_restores_stock_once_and_second_call_conflicts(monkeypatch):
    from app import app
    created = create_user('cancel-customer@example.test', 'password-12345', 'Cancel Customer', '0912345678')
    conn = get_db_connection()
    try:
        user_id = conn.execute('SELECT id FROM users WHERE email=?', ('cancel-customer@example.test',)).fetchone()['id']
        variant = conn.execute('SELECT id,stock_quantity FROM product_variants ORDER BY id LIMIT 1').fetchone()
        before = variant['stock_quantity']
    finally:
        conn.close()
    order = sp_create_order_and_deduct_stock(
        {'name': 'Cancel Customer', 'phone': '0912345678', 'address': '12 Duong A'},
        [{'variant_id': variant['id'], 'quantity': 1}], 'COD', customer_user_id=user_id)
    assert order['success']
    client = app.test_client()
    with client.session_transaction() as session:
        session['user_id'] = user_id
        session['csrf_token'] = 'cancel-csrf'
    monkeypatch.setattr('app._sync_catalog_in_background', lambda reason: None)
    url = f"/api/customer/orders/{order['order_id']}/cancel"
    first = client.post(url, headers={'X-CSRF-Token': 'cancel-csrf'})
    second = client.post(url, headers={'X-CSRF-Token': 'cancel-csrf'})
    assert first.status_code == 200
    assert second.status_code == 409
    conn = get_db_connection()
    try:
        after = conn.execute('SELECT stock_quantity FROM product_variants WHERE id=?', (variant['id'],)).fetchone()[0]
    finally:
        conn.close()
    assert after == before


def test_customer_pending_order_cap_is_enforced():
    from database.db import get_db_connection, sp_create_order_and_deduct_stock
    created = create_user('pending-customer@example.test', 'password-12345', 'Pending Customer', '0912345678')
    conn = get_db_connection()
    try:
        user_id = conn.execute('SELECT id FROM users WHERE email=?', ('pending-customer@example.test',)).fetchone()['id']
        variant_id = conn.execute('SELECT id FROM product_variants ORDER BY id LIMIT 1').fetchone()[0]
        conn.execute('UPDATE product_variants SET stock_quantity=20 WHERE id=?', (variant_id,))
        conn.commit()
    finally:
        conn.close()
    info = {'name': 'Pending Customer', 'phone': '0912345678', 'address': '12 Duong A'}
    for _ in range(3):
        assert sp_create_order_and_deduct_stock(info, [{'variant_id': variant_id, 'quantity': 1}], 'COD', customer_user_id=user_id)['success']
    limited = sp_create_order_and_deduct_stock(info, [{'variant_id': variant_id, 'quantity': 1}], 'COD', customer_user_id=user_id)
    assert limited['error_code'] == 'PENDING_ORDER_LIMIT'
