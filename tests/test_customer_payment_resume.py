"""Owner-only resume metadata and local simulator state transitions."""
from uuid import uuid4

from database.db import create_user, get_db_connection, sp_create_order_and_deduct_stock
from services.payment_service import OFFICIAL_TEST_CARDS

def _customer():
    from app import app
    email = f"payment-{uuid4().hex}@example.test"
    assert create_user(email, "test-password-123", "Payment Test")["success"]
    conn = get_db_connection()
    try:
        uid = conn.execute("SELECT id FROM users WHERE email=?", (email,)).fetchone()["id"]
    finally:
        conn.close()
    client = app.test_client()
    with client.session_transaction() as session:
        session["user_id"] = uid
        session["csrf_token"] = "payment-test-csrf"
    return client, uid

def _order(uid):
    conn = get_db_connection()
    try:
        variant = conn.execute("""SELECT v.id, v.stock_quantity FROM product_variants v
            JOIN products p ON p.id=v.product_id
            WHERE p.is_published=1 AND v.stock_quantity>=2 ORDER BY v.id LIMIT 1""").fetchone()
    finally:
        conn.close()
    assert variant is not None
    result = sp_create_order_and_deduct_stock(
        {"name":"Payment Test","phone":"0901234567","address":"Test address"},
        [{"variant_id":variant["id"],"quantity":1}], customer_user_id=uid)
    assert result["success"], result
    return result, variant["id"], variant["stock_quantity"]

def _stock(variant_id):
    conn = get_db_connection()
    try:
        return conn.execute("SELECT stock_quantity FROM product_variants WHERE id=?", (variant_id,)).fetchone()[0]
    finally:
        conn.close()

def _pay(client, result, sample_id, otp=None):
    sample = next(s for s in OFFICIAL_TEST_CARDS if s["id"] == sample_id)
    return client.post("/api/payment/process-card", json={
        "transaction_code":result["transaction_code"],"payment_type":sample["category"],
        "card_data":{k:sample[k] for k in ("card_number","expiry_date","cvv")},
        "otp":sample["otp"] if otp is None else otp,
    }, headers={"X-CSRF-Token":"payment-test-csrf"})

def test_pending_payment_metadata_is_owner_only_and_minimal():
    from app import app
    client, uid = _customer()
    other, _ = _customer()
    result, _, _ = _order(uid)
    path = f"/api/customer/orders/{result['order_id']}"
    response = client.get(path)
    assert response.status_code == 200
    assert response.json["payment"] == {"transaction_code":result["transaction_code"],
        "status":"PENDING","amount":result["total_amount"]}
    assert other.get(path).status_code == 404
    assert app.test_client().get(path).status_code == 401
    assert _pay(other, result, "visa_success").status_code == 404

def test_invalid_otp_decline_then_success_preserves_stock_and_removes_pending_metadata():
    client, uid = _customer()
    result, variant, before = _order(uid)
    path = f"/api/customer/orders/{result['order_id']}"
    assert _stock(variant) == before - 1
    for sample, otp, code in [("visa_success","000000","INVALID_OTP"),("visa_declined",None,"INSUFFICIENT_FUNDS")]:
        response = _pay(client, result, sample, otp)
        assert response.status_code == 400
        assert response.json["error_code"] == code
        assert client.get(path).json["order"]["status"] == "PENDING_PAYMENT"
        assert _stock(variant) == before - 1
    assert _pay(client, result, "visa_success").status_code == 200
    detail = client.get(path).json
    assert detail["order"]["status"] == "PAID"
    assert detail["payment"] is None
    assert _stock(variant) == before - 1

def test_cancel_owner_pending_restores_stock_once(monkeypatch):
    import app as app_module
    monkeypatch.setattr(app_module, "_sync_catalog_in_background", lambda reason: None)
    client, uid = _customer()
    other, _ = _customer()
    result, variant, before = _order(uid)
    path = f"/api/customer/orders/{result['order_id']}"
    headers = {"X-CSRF-Token":"payment-test-csrf"}
    assert client.post(path+"/cancel", json={}).status_code == 403
    assert other.post(path+"/cancel", json={}, headers=headers).status_code == 404
    assert client.post(path+"/cancel", json={}, headers=headers).status_code == 200
    assert _stock(variant) == before
    assert client.get(path).json["payment"] is None
    assert client.get(path).json["order"]["status"] == "CANCELLED"
    assert client.post(path+"/cancel", json={}, headers=headers).status_code == 409
    assert _stock(variant) == before
