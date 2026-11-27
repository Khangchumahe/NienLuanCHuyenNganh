import json
import hmac
import hashlib
import os

from database.db import create_user
from services.payment_service import (
    generate_checksum, verify_checksum, verify_zalopay_callback_mac,
)


def test_checksum_normalizes_float_and_integer_vnd():
    signature = generate_checksum("TRX-CHECK-1", 349000.0)
    assert verify_checksum("TRX-CHECK-1", 349000, signature)
    assert not verify_checksum("TRX-CHECK-1", 349000.5, signature)


def test_simulation_callback_is_disabled_outside_development(monkeypatch):
    from app import app

    created = create_user("pay-sim-test@example.test", "password-12345", "Test")
    assert created["success"]
    from database.db import get_db_connection
    conn = get_db_connection()
    try:
        user_id = conn.execute("SELECT id FROM users WHERE email=?", ("pay-sim-test@example.test",)).fetchone()["id"]
    finally:
        conn.close()
    client = app.test_client()
    with client.session_transaction() as session:
        session["user_id"] = user_id
        session["csrf_token"] = "test-csrf"
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.delenv("ALLOW_PAYMENT_SIMULATION", raising=False)
    assert app.test_client().post('/api/payment/simulate-callback', json={}).status_code == 403
    response = client.post("/api/payment/simulate-callback", json={}, headers={"X-CSRF-Token": "test-csrf"})
    assert response.status_code == 403


def test_zalopay_callback_mac_verification():
    key = "test-key"
    data = '{"transaction_code":"TRX-1","status":"SUCCESS"}'
    mac = hmac.new(key.encode(), data.encode(), hashlib.sha256).hexdigest()
    assert verify_zalopay_callback_mac(data, mac, key=key)
    assert not verify_zalopay_callback_mac(data, "0" * 64, key=key)


def test_simulated_server_webhook_rejects_bad_mac_and_accepts_valid_mac():
    from app import app
    data = json.dumps({'transaction_code': 'TRX-WEBHOOK-UNKNOWN', 'status': 'SUCCESS'}, separators=(',', ':'))
    key = os.environ['ZALOPAY_KEY2']
    mac = hmac.new(key.encode(), data.encode(), hashlib.sha256).hexdigest()
    client = app.test_client()
    rejected = client.post('/api/payment/zalopay/webhook', json={'data': data, 'mac': '0' * 64})
    accepted = client.post('/api/payment/zalopay/webhook', json={'data': data, 'mac': mac})
    assert rejected.status_code == 403
    assert accepted.status_code == 404


def test_security_headers_are_set_on_responses():
    from app import app
    response = app.test_client().get('/api/health') if app.url_map._rules_by_endpoint.get('api_health') else app.test_client().get('/')
    assert response.headers['X-Content-Type-Options'] == 'nosniff'
    assert response.headers['X-Frame-Options'] == 'DENY'
    assert 'frame-ancestors' in response.headers['Content-Security-Policy']
