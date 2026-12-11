import re

from database import db


# Single source of expected authorization for all in-scope route/method pairs.
ROUTE_EXPECTATIONS = {
    ('POST', '/api/ai/sync-rag'): {'ADMIN'},
    ('POST', '/api/admin/rag/reindex'): {'ADMIN'},
    ('GET', '/api/admin/stats'): {'ADMIN'},
    ('GET', '/api/admin/llm-usage'): {'ADMIN'},
    ('GET', '/api/admin/products'): {'STAFF', 'ADMIN'},
    ('POST', '/api/admin/products'): {'ADMIN'},
    ('PUT', '/api/admin/products/<int:product_id>'): {'ADMIN'},
    ('PATCH', '/api/admin/products/<int:product_id>/visibility'): {'ADMIN'},
    ('DELETE', '/api/admin/products/<int:product_id>'): {'ADMIN'},
    ('PATCH', '/api/admin/variants/<int:variant_id>/stock'): {'STAFF', 'ADMIN'},
    ('GET', '/api/admin/products/<int:product_id>/variants'): {'STAFF', 'ADMIN'},
    ('POST', '/api/admin/products/<int:product_id>/variants'): {'ADMIN'},
    ('GET', '/api/admin/orders'): {'STAFF', 'ADMIN'},
    ('GET', '/api/admin/orders/<int:order_id>'): {'STAFF', 'ADMIN'},
    ('PATCH', '/api/admin/orders/<int:order_id>/status'): {'STAFF', 'ADMIN'},
    ('GET', '/api/admin/dashboard/summary'): {'ADMIN'},
    ('GET', '/api/admin/dashboard/sales'): {'ADMIN'},
    ('GET', '/api/admin/coupons'): {'ADMIN'},
    ('POST', '/api/admin/coupons'): {'ADMIN'},
    ('PUT', '/api/admin/coupons/<int:coupon_id>'): {'ADMIN'},
    ('GET', '/api/admin/stock-receipts'): {'STAFF', 'ADMIN'},
    ('POST', '/api/admin/stock-receipts'): {'STAFF', 'ADMIN'},
    ('GET', '/api/customer/addresses'): {'CUSTOMER'},
    ('POST', '/api/customer/addresses'): {'CUSTOMER'},
    ('PUT', '/api/customer/addresses/<int:address_id>'): {'CUSTOMER'},
    ('DELETE', '/api/customer/addresses/<int:address_id>'): {'CUSTOMER'},
    ('GET', '/api/customer/orders'): {'CUSTOMER'},
    ('GET', '/api/customer/orders/<int:order_id>'): {'CUSTOMER'},
    ('POST', '/api/customer/orders/<int:order_id>/cancel'): {'CUSTOMER'},
    ('PATCH', '/api/customer/profile'): {'CUSTOMER'},
    ('POST', '/api/customer/checkout'): {'CUSTOMER'},
    ('GET', '/api/customer/favorites'): {'CUSTOMER'},
    ('PUT', '/api/customer/favorites/<int:product_id>'): {'CUSTOMER'},
    ('DELETE', '/api/customer/favorites/<int:product_id>'): {'CUSTOMER'},
}

ROLES = ('ANONYMOUS', 'CUSTOMER', 'STAFF', 'ADMIN')


def test_all_admin_customer_and_sync_routes_match_role_matrix(monkeypatch):
    import app as app_module

    monkeypatch.setattr(app_module.rag_index_refresh_service, 'reindex_all', lambda: 0)
    app = app_module.app
    observed = set()
    for rule in app.url_map.iter_rules():
        if rule.rule.startswith(('/api/admin/', '/api/customer/')) or rule.rule == '/api/ai/sync-rag':
            for method in rule.methods - {'HEAD', 'OPTIONS'}:
                observed.add((method, rule.rule))
    assert observed == set(ROUTE_EXPECTATIONS), (
        f"Cần cập nhật ROUTE_EXPECTATIONS. Thiếu={observed-set(ROUTE_EXPECTATIONS)}, "
        f"thừa={set(ROUTE_EXPECTATIONS)-observed}"
    )

    user_ids = {}
    for role in ('CUSTOMER', 'STAFF', 'ADMIN'):
        result = db._create_user_with_role(f'matrix-{role.lower()}@example.test', 'matrix-pass-123', role, '0900000000', role=role)
        assert result['success']
        user_ids[role] = result['user_id']

    statuses = {}
    for method, rule in sorted(observed):
        path = re.sub(r'<int:[^>]+>', '999999', rule)
        for role in ROLES:
            client = app.test_client()
            if role != 'ANONYMOUS':
                with client.session_transaction() as sess:
                    sess['user_id'] = user_ids[role]
                    sess['csrf_token'] = 'route-matrix-csrf'
            response = client.open(path, method=method, json={}, headers={'X-CSRF-Token': 'route-matrix-csrf'})
            allowed = role in ROUTE_EXPECTATIONS[(method, rule)]
            if role == 'ANONYMOUS':
                expected = 401
                assert response.status_code == expected, (method, rule, role, response.status_code)
            elif not allowed:
                expected = 403
                assert response.status_code == expected, (method, rule, role, response.status_code)
            else:
                assert response.status_code not in (401, 403), (method, rule, role, response.status_code)
                expected = f'cho phép ({response.status_code})'
            statuses[(method, rule, role)] = expected

    app.config['ROUTE_PERMISSION_MATRIX_LAST_RUN'] = statuses


def test_staff_can_update_inventory_and_fulfill_paid_order():
    import app as app_module

    customer = db._create_user_with_role('staff-flow-customer@example.test', 'matrix-pass-123',
                                         'Order Customer', '0900000001', role='CUSTOMER')
    staff = db._create_user_with_role('staff-flow-staff@example.test', 'matrix-pass-123',
                                       'Order Staff', '0900000002', role='STAFF')
    order = db.sp_create_order_and_deduct_stock(
        {'name': 'Order Customer', 'phone': '0900000001', 'address': 'Test address'},
        [{'variant_id': 1, 'quantity': 1}], customer_user_id=customer['user_id'],
    )
    assert order['success']
    paid = db.sp_process_payment_webhook(order['transaction_code'], 'SUCCESS', customer_user_id=customer['user_id'])
    assert paid['success']

    client = app_module.app.test_client()
    with client.session_transaction() as sess:
        sess['user_id'] = staff['user_id']
        sess['csrf_token'] = 'staff-flow-csrf'
    response = client.patch(f"/api/admin/orders/{order['order_id']}/status", json={'status': 'SHIPPING'},
                            headers={'X-CSRF-Token': 'staff-flow-csrf'})
    assert response.status_code == 200
    response = client.patch('/api/admin/variants/1/stock', json={'stock_quantity': 777},
                            headers={'X-CSRF-Token': 'staff-flow-csrf'})
    assert response.status_code == 200
    conn = db.get_db_connection()
    try:
        assert conn.execute('SELECT status FROM orders WHERE id=?', (order['order_id'],)).fetchone()[0] == 'SHIPPING'
        assert conn.execute('SELECT stock_quantity FROM product_variants WHERE id=1').fetchone()[0] == 777
        actions = {row[0] for row in conn.execute("SELECT action FROM admin_audit_logs WHERE user_id=?", (staff['user_id'],))}
    finally:
        conn.close()
    assert {'change_stock', 'change_status'} <= actions
