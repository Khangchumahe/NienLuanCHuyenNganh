from database.db import create_user, get_db_connection


def test_health_categories_and_paginated_products():
    from app import app
    client = app.test_client()
    assert client.get('/api/health').get_json()['status'] == 'ok'
    assert client.get('/api/categories').status_code == 200
    page = client.get('/api/products?page=1&page_size=1').get_json()
    assert len(page['products']) == 1
    assert page['pagination']['page_size'] == 1
    assert page['data']['products'] == page['products']


def test_html_error_negotiation_and_api_json_error():
    from app import app
    client = app.test_client()
    page = client.get('/missing-page', headers={'Accept': 'text/html'})
    assert page.status_code == 404 and page.mimetype == 'text/html'
    api = client.get('/api/missing-page', headers={'Accept': 'text/html'})
    assert api.status_code == 404 and api.is_json
    assert api.get_json()['error']


def test_cors_allows_configured_local_origin_with_credentials(monkeypatch):
    import app as app_module
    monkeypatch.setattr(app_module, '_cors_origins', ['http://localhost:5173'])
    monkeypatch.setattr(app_module, 'CORS', None)
    response = app_module.app.test_client().options(
        '/api/health', headers={'Origin': 'http://localhost:5173', 'Access-Control-Request-Method': 'GET'}
    )
    assert response.headers['Access-Control-Allow-Origin'] == 'http://localhost:5173'
    assert response.headers['Access-Control-Allow-Credentials'] == 'true'
    assert 'X-CSRF-Token' in response.headers['Access-Control-Allow-Headers']
    assert {'PUT', 'PATCH', 'DELETE'} <= set(response.headers['Access-Control-Allow-Methods'].split(', '))
    denied = app_module.app.test_client().options(
        '/api/health', headers={'Origin': 'https://attacker.invalid', 'Access-Control-Request-Method': 'GET'}
    )
    assert 'Access-Control-Allow-Origin' not in denied.headers


def test_cors_login_csrf_write_flow_for_react_origin(monkeypatch):
    import app as app_module
    monkeypatch.setattr(app_module, '_cors_origins', ['http://localhost:5173'])
    monkeypatch.setattr(app_module, 'CORS', None)
    email = 'cors-customer@example.test'
    assert create_user(email, 'secure-password-123', 'CORS Customer', '0912345678')['success']
    client = app_module.app.test_client()
    origin_headers = {'Origin': 'http://localhost:5173'}
    login = client.post('/api/auth/login', json={'email': email, 'password': 'secure-password-123'}, headers=origin_headers)
    assert login.status_code == 200
    csrf = login.get_json()['csrf_token']
    response = client.patch('/api/customer/profile', json={'full_name': 'CORS Customer', 'phone': '0912345678'},
                            headers={**origin_headers, 'X-CSRF-Token': csrf})
    assert response.status_code == 200
    assert response.headers['Access-Control-Allow-Credentials'] == 'true'


def test_security_headers_cover_store_customer_admin_and_api_pages():
    from app import app
    created = create_user('headers-admin@example.test', 'secure-password-123', 'Headers Admin')
    conn = get_db_connection()
    try:
        conn.execute("UPDATE users SET role='ADMIN' WHERE id=?", (created['user_id'],))
        conn.commit()
    finally:
        conn.close()
    client = app.test_client()
    with client.session_transaction() as session:
        session['user_id'] = created['user_id']
    for path in ('/', '/customer', '/admin/dashboard', '/api/health'):
        response = client.get(path)
        assert response.headers['X-Content-Type-Options'] == 'nosniff'
        assert response.headers['X-Frame-Options'] == 'DENY'
        assert response.headers['Referrer-Policy']
        csp = response.headers['Content-Security-Policy']
        assert 'frame-ancestors \'none\'' in csp
        assert "'unsafe-inline'" in csp
    assert 'https://fonts.googleapis.com' in app.test_client().get('/').headers['Content-Security-Policy']


def test_all_routes_marked_csrf_require_valid_token_dynamically():
    from app import app
    created_admin = create_user('csrf-admin@example.test', 'secure-password-123', 'CSRF Admin')
    created_customer = create_user('csrf-customer2@example.test', 'secure-password-123', 'CSRF Customer', '0912345678')
    conn = get_db_connection()
    try:
        conn.execute("UPDATE users SET role='ADMIN' WHERE id=?", (created_admin['user_id'],))
        conn.commit()
    finally:
        conn.close()
    rules = [rule for rule in app.url_map.iter_rules()
             if getattr(app.view_functions[rule.endpoint], 'requires_csrf', False)]
    assert rules
    adapter = app.url_map.bind('localhost')
    for rule in rules:
        method = next(method for method in ('POST', 'PUT', 'PATCH', 'DELETE') if method in rule.methods)
        values = {name: rule._converters[name].to_url(1 if rule._converters[name].__class__.__name__ == 'IntegerConverter' else 'x')
                  for name in rule.arguments}
        path = adapter.build(rule.endpoint, values, force_external=False)
        user = created_customer if '/api/customer/' in path or '/api/payment/' in path or '/api/orders/' in path else created_admin
        for token in ('', 'wrong-token'):
            client = app.test_client()
            with client.session_transaction() as session:
                session['user_id'] = user['user_id']
                session['csrf_token'] = 'valid-token'
            response = client.open(path, method=method, json={}, headers={'X-CSRF-Token': token})
            assert response.status_code == 403, (method, path, token, response.status_code)


def test_admin_orders_pagination_keeps_legacy_default():
    from app import app
    created = create_user('pagination-admin@example.test', 'password-12345', 'Admin')
    conn = get_db_connection()
    try:
        user_id = conn.execute('SELECT id FROM users WHERE email=?', ('pagination-admin@example.test',)).fetchone()['id']
        conn.execute("UPDATE users SET role='ADMIN' WHERE id=?", (user_id,))
        conn.commit()
    finally:
        conn.close()
    client = app.test_client()
    with client.session_transaction() as session:
        session['user_id'] = user_id
        session['csrf_token'] = 'pagination-csrf'
    response = client.get('/api/admin/orders?page=1&page_size=2')
    assert response.status_code == 200
    assert response.get_json()['pagination']['page_size'] == 2


def test_admin_price_and_visibility_changes_are_audited():
    from app import app
    create_user('audit-admin@example.test', 'password-12345', 'Audit Admin')
    conn = get_db_connection()
    try:
        user_id = conn.execute('SELECT id FROM users WHERE email=?', ('audit-admin@example.test',)).fetchone()['id']
        conn.execute("UPDATE users SET role='ADMIN' WHERE id=?", (user_id,))
        product = conn.execute('SELECT id,price,is_published FROM products LIMIT 1').fetchone()
        conn.commit()
    finally:
        conn.close()
    client = app.test_client()
    with client.session_transaction() as session:
        session['user_id'] = user_id
        session['csrf_token'] = 'audit-csrf'
    headers = {'X-CSRF-Token': 'audit-csrf'}
    price_update = client.put(f"/api/admin/products/{product['id']}", json={'price': product['price'] + 1000}, headers=headers)
    visibility = client.patch(f"/api/admin/products/{product['id']}/visibility", json={'is_published': not bool(product['is_published'])}, headers=headers)
    assert price_update.status_code == 200 and visibility.status_code == 200
    conn = get_db_connection()
    try:
        actions = {row['action'] for row in conn.execute('SELECT action FROM admin_audit_logs WHERE entity_id=?', (product['id'],))}
    finally:
        conn.close()
    assert {'change_price', 'change_visibility'} <= actions
