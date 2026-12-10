"""VNPay PAY and QueryDR contract tests using a test secret and fake transport."""
from contextlib import closing
import hashlib
import hmac
from importlib import import_module
import sqlite3
from urllib.parse import parse_qsl, urlencode, urlsplit

import pytest

from database.db import get_db_connection
from services import official_gateway as gateway
from test_customer_payment_resume import _customer, _stock

SECRET = "vnpay-test-only"
MERCHANT = "TEST1234"
IPN = "/payment/gateway/ipn/vnpay"
RETURN = "/payment/gateway/return/vnpay"
CSRF = {"X-CSRF-Token": "payment-test-csrf"}


def _digest(raw):
    return hmac.new(SECRET.encode(), raw.encode(), hashlib.sha512).hexdigest()


def _sign_pay(fields):
    return {**fields, "vnp_SecureHash": _digest(urlencode(sorted(fields.items())))}


@pytest.fixture
def started(monkeypatch, request):
    import app as app_module

    for key, value in {
        "APP_ENV": "development", "AURA_GATEWAY_ENABLED": "1",
        "AURA_GATEWAY_CALLBACK_BASE": "https://merchant.example.test",
        "AURA_GATEWAY_FRONTEND_URL": "http://127.0.0.1:5173",
        "AURA_VNPAY_TMN_CODE": MERCHANT, "AURA_VNPAY_HASH_SECRET": SECRET,
    }.items():
        monkeypatch.setenv(key, value)
    local = getattr(request, "param", False)
    monkeypatch.setenv("AURA_VNPAY_LOCAL_ONLY", "1" if local else "0")
    if local:
        monkeypatch.delenv("AURA_GATEWAY_CALLBACK_BASE")
    client, _ = _customer()
    with closing(get_db_connection()) as conn:
        variant, before = conn.execute("""SELECT v.id, v.stock_quantity FROM product_variants v
            JOIN products p ON p.id=v.product_id WHERE p.is_published=1
            AND v.stock_quantity>=2 ORDER BY v.id LIMIT 1""").fetchone()
    created = client.post("/api/customer/checkout", json={
        "customer": {"name": "Payment Test", "phone": "0901234567", "address": "Test address"},
        "items": [{"variant_id": variant, "quantity": 1}],
    }, headers=CSRF)
    assert created.status_code == 201, created.json
    order = created.json
    order_id = order["order_id"]
    path = f"/api/payment/gateway/{order_id}"
    assert client.post(path + "/start", json={"provider": "vnpay"}).status_code == 403
    other, _ = _customer()
    assert other.post(path + "/start", json={"provider": "vnpay"}, headers=CSRF).status_code == 404
    options = client.get(path).json
    assert "vnpay" in options["available"]
    assert options["vnpay_local"] is local
    made = client.post(path + "/start", json={"provider": "vnpay"}, headers=CSRF)
    assert made.status_code == 200, made.json
    attempt = made.json["gateway"]
    assert attempt["state"] == "OPEN" and attempt["qr_image"] is None
    assert client.post(path + "/start", json={"provider": "vnpay"}, headers=CSRF).json["gateway"] == attempt
    url = urlsplit(attempt["pay_url"])
    assert (url.scheme, url.hostname, url.path) == ("https", "sandbox.vnpayment.vn", "/paymentv2/vpcpay.html")
    params = dict(parse_qsl(url.query))
    assert params.pop("vnp_SecureHash") == _sign_pay(params)["vnp_SecureHash"]
    assert params["vnp_Amount"] == str(order["total_amount"] * 100)
    callback_origin = "http://127.0.0.1:5000" if local else "https://merchant.example.test"
    assert params["vnp_ReturnUrl"] == callback_origin + RETURN
    callback = {
        "vnp_TmnCode": MERCHANT, "vnp_TxnRef": params["vnp_TxnRef"],
        "vnp_Amount": params["vnp_Amount"], "vnp_TransactionNo": str(order_id + 10000),
        "vnp_ResponseCode": "00", "vnp_TransactionStatus": "00",
        "vnp_OrderInfo": params["vnp_OrderInfo"],
    }
    return client, app_module.app.test_client(), order_id, variant, before, callback, params


def _order_state(client, order_id):
    return client.get(f"/api/customer/orders/{order_id}").json["order"]["status"]


def test_vnpay_return_is_read_only_and_ipn_is_idempotent(started):
    client, public, order_id, variant, before, callback, _ = started
    assert _stock(variant) == before - 1
    assert public.get(RETURN, query_string=callback).status_code == 403
    assert public.head(IPN, query_string=_sign_pay(callback)).status_code == 405
    returned = public.get(RETURN, query_string=_sign_pay(callback))
    assert returned.status_code == 303
    assert returned.location == f"http://127.0.0.1:5173/#/order/{order_id}?vnpay_return=1"
    assert _order_state(client, order_id) == "PENDING_PAYMENT"
    assert public.get(IPN, query_string=callback).json["RspCode"] == "97"
    assert public.get(IPN, query_string=_sign_pay({**callback, "vnp_TxnRef": "missing"})).json["RspCode"] == "01"
    assert public.get(IPN, query_string=_sign_pay({**callback, "vnp_Amount": "123"})).json["RspCode"] == "04"
    assert public.get(IPN + "?" + urlencode(_sign_pay(callback)) + "&vnp_TxnRef=second").json["RspCode"] == "99"
    assert _order_state(client, order_id) == "PENDING_PAYMENT"
    assert public.get(IPN, query_string=_sign_pay(callback)).json["RspCode"] == "00"
    assert public.get(IPN, query_string=_sign_pay(callback)).json["RspCode"] == "02"
    assert _order_state(client, order_id) == "PAID"
    assert _stock(variant) == before - 1


def test_vnpay_signed_failure_restores_stock_once(started):
    client, public, order_id, variant, before, callback, _ = started
    uncertain = _sign_pay({**callback, "vnp_ResponseCode": "07", "vnp_TransactionStatus": "07"})
    assert public.get(IPN, query_string=uncertain).json["RspCode"] == "99"
    assert _order_state(client, order_id) == "PENDING_PAYMENT"
    assert _stock(variant) == before - 1

    failed = _sign_pay({**callback, "vnp_ResponseCode": "24", "vnp_TransactionStatus": "02", "vnp_TransactionNo": "0"})
    assert public.get(IPN, query_string=failed).json["RspCode"] == "00"
    assert public.get(IPN, query_string=failed).json["RspCode"] == "02"
    assert _order_state(client, order_id) == "CANCELLED"
    assert _stock(variant) == before
    assert public.get(IPN, query_string=_sign_pay(callback)).json["RspCode"] == "99"
    assert _order_state(client, order_id) == "CANCELLED"
    assert _stock(variant) == before


@pytest.mark.parametrize("started", [False, True], indirect=True, ids=["public-return", "local-return"])
@pytest.mark.parametrize("legacy_wire", [False, True], ids=["full-fields", "optional-fields"])
def test_vnpay_query_requires_signed_matching_transaction(started, monkeypatch, legacy_wire):
    client, public, order_id, variant, before, callback, params = started
    bad_signature = True

    def query(provider, action, request):
        assert (provider, action) == ("vnpay", "query")
        assert request["vnp_TransactionDate"] == params["vnp_CreateDate"]
        assert request["vnp_TxnRef"] == callback["vnp_TxnRef"]
        raw_request = "|".join(request[k] for k in (
            "vnp_RequestId", "vnp_Version", "vnp_Command", "vnp_TmnCode", "vnp_TxnRef",
            "vnp_TransactionDate", "vnp_CreateDate", "vnp_IpAddr", "vnp_OrderInfo",
        ))
        assert _digest(raw_request) == request["vnp_SecureHash"]
        pairs = (
            ("vnp_ResponseId", "1"), ("vnp_Command", "querydr"), ("vnp_ResponseCode", "00"),
            ("vnp_Message", "Success"), ("vnp_TmnCode", MERCHANT), ("vnp_TxnRef", callback["vnp_TxnRef"]),
            ("vnp_Amount", int(callback["vnp_Amount"])), ("vnp_BankCode", "NCB"),
            ("vnp_PayDate", "20261211152324"), ("vnp_TransactionNo", int(callback["vnp_TransactionNo"])),
            ("vnp_TransactionType", "01"), ("vnp_TransactionStatus", "00"),
            ("vnp_OrderInfo", params["vnp_OrderInfo"]), ("vnp_PromotionCode", ""), ("vnp_PromotionAmount", ""),
        )
        if legacy_wire:
            # Documented optional command is omitted, and numeric protocol
            # codes remain numbers until after the raw response is verified.
            content = dict(pairs[:13])
            del content["vnp_Command"]
            content.update(vnp_ResponseCode=0, vnp_TransactionStatus=0, vnp_TransactionType=1)
            signed = "|".join(str(content.get(key, "")) for key, _ in pairs[:13])
            content.update(vnp_PromotionCode=None, vnp_PromotionAmount="")
        else:
            content = dict(pairs)
            signed = "|".join(str(value) for _, value in pairs)
        if wrong_reference:
            content["vnp_TxnRef"] = "different-reference"
            fields = pairs[:13] if legacy_wire else pairs
            signed = "|".join(str(content.get(key, "")) for key, _ in fields)
        content["vnp_SecureHash"] = "0" * 128 if bad_signature else _digest(signed)
        return content

    wrong_reference = False
    monkeypatch.setattr(gateway, "_post", query)
    path = f"/api/payment/gateway/{order_id}/reconcile"
    assert client.post(path, json={}, headers=CSRF).status_code == 502
    assert _order_state(client, order_id) == "PENDING_PAYMENT"
    bad_signature = False
    wrong_reference = True
    assert client.post(path, json={}, headers=CSRF).status_code == 502
    assert _order_state(client, order_id) == "PENDING_PAYMENT"
    wrong_reference = False
    assert client.post(path, json={}, headers=CSRF).json["verified"] is True
    assert _order_state(client, order_id) == "PAID"
    assert _stock(variant) == before - 1
    assert public.get(IPN, query_string=_sign_pay(callback)).json["RspCode"] == "02"


def test_expired_vnpay_attempt_hides_url_without_releasing_unknown_funds(started):
    client, _, order_id, variant, before, _, _ = started
    with closing(get_db_connection()) as conn, conn:
        conn.execute("UPDATE gateway_attempts SET provider_created_at=? WHERE order_id=?",
                     ("20200101000000", order_id))
    attempt = client.get(f"/api/payment/gateway/{order_id}").json["gateway"]
    assert (attempt["state"], attempt["pay_url"]) == ("UNKNOWN", None)
    assert _order_state(client, order_id) == "PENDING_PAYMENT"
    assert _stock(variant) == before - 1


def test_vnpay_migration_preserves_existing_official_attempt():
    old = import_module("database.migrations.009_gateway_attempts")
    new = import_module("database.migrations.010_vnpay_gateway")
    with closing(sqlite3.connect(":memory:")) as conn:
        conn.executescript("""
            PRAGMA foreign_keys = ON;
            CREATE TABLE orders (id INTEGER PRIMARY KEY, status TEXT NOT NULL);
            CREATE TABLE payments (transaction_code TEXT PRIMARY KEY, order_id INTEGER, status TEXT);
            INSERT INTO orders VALUES (1, 'PENDING_PAYMENT');
            INSERT INTO payments VALUES ('TRX-1', 1, 'PENDING');
        """)
        old.migrate(conn)
        conn.execute("""INSERT INTO gateway_attempts (
            order_id,transaction_code,provider,merchant_id,provider_order_id,request_id,
            amount,state,pay_url,qr_payload) VALUES
            (1,'TRX-1','momo','old-merchant','old-ref','old-req',5000,'OPEN','old-url','old-qr')""")
        before = conn.execute("SELECT * FROM gateway_attempts").fetchone()
        conn.commit()
        new.migrate(conn)
        conn.commit()
        attempt = conn.execute("SELECT * FROM gateway_attempts").fetchone()
        assert attempt[:-1] == before
        assert attempt[-1] is None
        assert conn.execute("PRAGMA foreign_key_check").fetchall() == []
        with pytest.raises(sqlite3.IntegrityError, match="requires provider reconciliation"):
            conn.execute("UPDATE orders SET status='CANCELLED' WHERE id=1")


def test_vnpay_placeholder_is_explained_and_never_offered(monkeypatch):
    for key, value in {
        "APP_ENV": "development", "AURA_GATEWAY_ENABLED": "1",
        "AURA_GATEWAY_CALLBACK_BASE": "https://ten-mien-test-cua-ban",
        "AURA_VNPAY_TMN_CODE": MERCHANT, "AURA_VNPAY_HASH_SECRET": SECRET,
    }.items():
        monkeypatch.setenv(key, value)
    client, uid = _customer()
    from test_customer_payment_resume import _order
    order, _, _ = _order(uid)
    path = f"/api/payment/gateway/{order['order_id']}"
    state = client.get(path).json
    assert "vnpay" not in state["available"]
    assert "AURA_GATEWAY_CALLBACK_BASE" in state["vnpay_setup_error"]
    assert SECRET not in str(state)
    result = client.post(path + "/start", json={"provider": "vnpay"}, headers=CSRF)
    assert result.status_code == 503
    assert result.json["error"] == state["vnpay_setup_error"]


def test_vnpay_old_return_origin_requires_reconciliation(started, monkeypatch):
    client, _, order_id, _, _, _, _ = started
    monkeypatch.setenv("AURA_GATEWAY_CALLBACK_BASE", "https://new-tunnel.example.test")
    attempt = client.get(f"/api/payment/gateway/{order_id}").json["gateway"]
    assert (attempt["state"], attempt["pay_url"]) == ("UNKNOWN", None)
    assert _order_state(client, order_id) == "PENDING_PAYMENT"


def test_vnpay_retry_reopens_same_order_only_after_confirmed_failure(started):
    client, public, order_id, variant, before, callback, _ = started
    path = f"/api/payment/gateway/{order_id}"
    old_ref = callback["vnp_TxnRef"]
    retry = {"provider": "vnpay", "retry_ref": old_ref}
    assert client.post(path + "/start", json=retry, headers=CSRF).status_code == 409

    uncertain = _sign_pay({**callback, "vnp_ResponseCode": "04", "vnp_TransactionStatus": "04"})
    assert public.get(IPN, query_string=uncertain).json["RspCode"] == "99"
    assert client.post(path + "/start", json=retry, headers=CSRF).status_code == 409
    assert _stock(variant) == before - 1

    expired = _sign_pay({**callback, "vnp_ResponseCode": "11", "vnp_TransactionStatus": "02", "vnp_TransactionNo": "0"})
    assert public.get(IPN, query_string=expired).json["RspCode"] == "00"
    assert _order_state(client, order_id) == "CANCELLED"
    assert client.get(path).json["gateway"]["retry_ref"] == old_ref
    assert _stock(variant) == before
    assert client.post(path + "/start", json=retry).status_code == 403
    other, _ = _customer()
    assert other.post(path + "/start", json=retry, headers=CSRF).status_code == 404

    opened = client.post(path + "/start", json=retry, headers=CSRF)
    assert opened.status_code == 200, opened.json
    current = opened.json["gateway"]
    new_ref = dict(parse_qsl(urlsplit(current["pay_url"]).query))["vnp_TxnRef"]
    assert current["state"] == "OPEN" and new_ref != old_ref
    assert _order_state(client, order_id) == "PENDING_PAYMENT"
    assert _stock(variant) == before - 1
    assert client.post(path + "/start", json=retry, headers=CSRF).json["gateway"] == current
    assert _stock(variant) == before - 1

    assert public.get(IPN, query_string=expired).json["RspCode"] == "02"
    assert public.get(IPN, query_string=_sign_pay(callback)).json["RspCode"] == "99"
    assert public.get(RETURN, query_string=expired).location.endswith(f"/#/order/{order_id}")
    still_open = client.get(path).json["gateway"]
    assert still_open == current
    signed_success = _sign_pay({**callback, "vnp_TxnRef": new_ref})
    assert public.get(IPN, query_string=signed_success).json["RspCode"] == "00"
    assert _order_state(client, order_id) == "PAID"
    assert _stock(variant) == before - 1


def test_vnpay_retry_keeps_failed_order_when_stock_unavailable(started):
    client, public, order_id, variant, _, callback, _ = started
    failed = _sign_pay({**callback, "vnp_ResponseCode": "24", "vnp_TransactionStatus": "02", "vnp_TransactionNo": "0"})
    assert public.get(IPN, query_string=failed).json["RspCode"] == "00"
    with closing(get_db_connection()) as conn, conn:
        conn.execute("UPDATE product_variants SET stock_quantity=0 WHERE id=?", (variant,))
    path = f"/api/payment/gateway/{order_id}"
    retry = {"provider": "vnpay", "retry_ref": callback["vnp_TxnRef"]}
    assert client.post(path + "/start", json=retry, headers=CSRF).status_code == 409
    assert _order_state(client, order_id) == "CANCELLED"
    assert client.get(path).json["gateway"]["retry_ref"] == retry["retry_ref"]
    with closing(get_db_connection()) as conn:
        assert conn.execute("SELECT COUNT(*) FROM vnpay_failed_attempts").fetchone()[0] == 0


@pytest.mark.parametrize(("provider_status", "expected_order", "expected_http"), [
    ("01", "PENDING_PAYMENT", 409),
    ("00", "PAID", 409),
    ("02", "CANCELLED", 200),
])
def test_vnpay_cancel_checks_provider_before_releasing_stock(
    started, monkeypatch, provider_status, expected_order, expected_http,
):
    from services import vnpay

    client, _, order_id, variant, before, callback, _ = started
    path = f"/api/customer/orders/{order_id}/cancel"
    queries = []

    def query(provider, action, request):
        assert (provider, action) == ("vnpay", "query")
        assert request["vnp_TxnRef"] == callback["vnp_TxnRef"]
        queries.append(request)
        reply = {
            "vnp_ResponseId": "1", "vnp_Command": "querydr", "vnp_ResponseCode": "00",
            "vnp_Message": "Success", "vnp_TmnCode": MERCHANT, "vnp_TxnRef": callback["vnp_TxnRef"],
            "vnp_Amount": callback["vnp_Amount"], "vnp_BankCode": "NCB",
            "vnp_TransactionNo": callback["vnp_TransactionNo"], "vnp_TransactionType": "01",
            "vnp_TransactionStatus": provider_status, "vnp_OrderInfo": callback["vnp_OrderInfo"],
        }
        reply["vnp_SecureHash"] = _digest(vnpay.pipe_message(reply, vnpay.QUERY_RESPONSE_FIELDS))
        return reply

    monkeypatch.setattr(gateway, "_post", query)
    assert client.post(path, json={}).status_code == 403
    other, _ = _customer()
    assert other.post(path, json={}, headers=CSRF).status_code == 404
    assert not queries
    response = client.post(path, json={}, headers=CSRF)
    assert response.status_code == expected_http, response.json
    assert len(queries) == 1
    assert _order_state(client, order_id) == expected_order
    assert _stock(variant) == (before if expected_order == "CANCELLED" else before - 1)
    if expected_order == "CANCELLED":
        assert response.json["order_id"] == order_id
        assert response.json["new_status"] == "CANCELLED"
        assert client.post(path, json={}, headers=CSRF).json["duplicate"]
        assert len(queries) == 1
        assert _stock(variant) == before



def test_vnpay_rejected_request_does_not_confirm_payment(started, monkeypatch):
    client, _, order_id, _, _, _, _ = started
    monkeypatch.setattr(gateway, "_post", lambda *args: {"vnp_ResponseCode": "97"})
    response = client.post(f"/api/payment/gateway/{order_id}/reconcile", json={}, headers=CSRF)
    assert response.status_code == 502
    assert "(97)" in response.json["error"]
    assert _order_state(client, order_id) == "PENDING_PAYMENT"


@pytest.mark.parametrize("signed_amount", ["raw-decimal", "integer"])
def test_vnpay_query_preserves_and_verifies_whole_decimal_amount(started, monkeypatch, signed_amount):
    import json
    from services import vnpay

    client, _, order_id, variant, before, callback, _ = started
    exact_decimal = callback["vnp_Amount"] + ".00"
    signed = {
        "vnp_ResponseId": "1", "vnp_Command": "querydr", "vnp_ResponseCode": "00",
        "vnp_Message": "Success", "vnp_TmnCode": MERCHANT, "vnp_TxnRef": callback["vnp_TxnRef"],
        "vnp_Amount": exact_decimal if signed_amount == "raw-decimal" else callback["vnp_Amount"],
        "vnp_BankCode": "NCB", "vnp_TransactionNo": callback["vnp_TransactionNo"],
        "vnp_TransactionType": "01", "vnp_TransactionStatus": "00", "vnp_OrderInfo": "Test",
    }
    digest = _digest(vnpay.pipe_message(signed, vnpay.QUERY_RESPONSE_FIELDS))
    wire = json.dumps({**signed, "vnp_Amount": "AMOUNT", "vnp_SecureHash": digest})
    wire = wire.replace('"AMOUNT"', exact_decimal).encode()

    class Response:
        def __enter__(self):
            return self

        def __exit__(self, *_):
            pass

        def read(self, _size):
            return wire

        def open(self, request, *, timeout):
            assert request.full_url == vnpay.QUERY_URL
            return self

    monkeypatch.setattr(gateway, "build_opener", lambda *_: Response())
    result = client.post(f"/api/payment/gateway/{order_id}/reconcile", json={}, headers=CSRF)
    assert result.json["verified"] is True
    assert _order_state(client, order_id) == "PAID"
    assert _stock(variant) == before - 1


def test_vnpay_signature_failure_logs_only_sanitized_diagnostics(started, monkeypatch, caplog):
    client, _, order_id, _, _, callback, _ = started
    sent_signature = "a" * 128
    private_message = "private details"
    reply = {**callback, "vnp_Message": private_message, "vnp_SecureHash": sent_signature}
    monkeypatch.setattr(gateway, "_post", lambda *args: reply)
    response = client.post(f"/api/payment/gateway/{order_id}/reconcile", json={}, headers=CSRF)
    assert response.status_code == 502
    assert _order_state(client, order_id) == "PENDING_PAYMENT"
    record = next(r for r in caplog.records if "VNPay QueryDR diagnostics:" in r.message)
    assert '"signature_length":128' in record.message
    assert '"reference_matches":true' in record.message
    assert all(value not in record.message for value in [
        SECRET, MERCHANT, callback["vnp_TxnRef"], sent_signature, private_message,
    ])


@pytest.mark.parametrize(("provider_message", "logged_message"), [
    ("Other error", "Other error"),
    ("System temporarily unavailable.", "System temporarily unavailable."),
    ("Số thẻ 1234 5678 1234 5678", None),
    (f"Merchant {MERCHANT} is disabled", None),
    (f"Secret {SECRET}", None),
    ("Request https://example.com", None),
])
def test_vnpay_query99_logs_only_short_safe_error_and_leaves_order_pending(
    started, monkeypatch, caplog, provider_message, logged_message,
):
    import json

    client, _, order_id, variant, before, _, _ = started
    monkeypatch.setattr(gateway, "_post", lambda *args: {
        "vnp_ResponseCode": "99", "vnp_Message": provider_message,
    })
    response = client.post(f"/api/payment/gateway/{order_id}/reconcile", json={}, headers=CSRF)
    assert response.status_code == 502
    assert "đối soát (99)" in response.json["error"]
    assert _order_state(client, order_id) == "PENDING_PAYMENT"
    assert _stock(variant) == before - 1
    record = next(r for r in caplog.records if "VNPay QueryDR diagnostics:" in r.message)
    diagnostics = json.loads(record.message.partition(": ")[2])
    assert diagnostics["response_code"] == "99"
    assert diagnostics["provider_message"] == logged_message
    assert diagnostics["signature_length"] is None
    if logged_message is None:
        assert provider_message not in record.message


@pytest.mark.parametrize("started", [True], indirect=True, ids=["local-return"])
def test_local_signed_success_confirms_order_when_querydr_is_unavailable(started, monkeypatch):
    client, public, order_id, variant, before, callback, _ = started
    path = f"/api/payment/gateway/{order_id}/reconcile"
    queries = []

    def unavailable(*args):
        queries.append(args)
        return {"vnp_ResponseCode": "99", "vnp_Message": "Unexpected error"}

    monkeypatch.setattr(gateway, "_post", unavailable)
    assert client.post(path, json={}, headers=CSRF).status_code == 502
    assert _order_state(client, order_id) == "PENDING_PAYMENT"

    assert public.head(RETURN, query_string=_sign_pay(callback)).status_code == 405
    assert public.get(RETURN, query_string=callback).status_code == 403
    assert public.get(RETURN, query_string=_sign_pay({**callback, "vnp_Amount": "100"})).status_code == 422
    assert public.get(RETURN, query_string=_sign_pay({**callback, "vnp_TransactionNo": "0"})).status_code == 422
    unsuccessful = _sign_pay({**callback, "vnp_ResponseCode": "24", "vnp_TransactionStatus": "02"})
    assert public.get(RETURN, query_string=unsuccessful).status_code == 303
    assert client.post(path, json={}, headers=CSRF).status_code == 502

    returned = public.get(RETURN, query_string=_sign_pay(callback))
    assert returned.status_code == 303
    assert returned.location.endswith(f"/#/order/{order_id}?vnpay_return=1")
    assert _order_state(client, order_id) == "PENDING_PAYMENT"
    assert _stock(variant) == before - 1
    assert public.get(IPN, query_string=unsuccessful).json["RspCode"] == "99"
    other, _ = _customer()
    assert other.post(path, json={}, headers=CSRF).status_code == 404
    assert client.post(path, json={}).status_code == 403

    assert client.post(path, json={}, headers=CSRF).json["verified"] is True
    assert client.post(path, json={}, headers=CSRF).json["verified"] is True
    assert len(queries) == 2
    assert _order_state(client, order_id) == "PAID"
    assert _stock(variant) == before - 1
    assert public.get(IPN, query_string=_sign_pay(callback)).json["RspCode"] == "02"


def test_public_signed_return_does_not_settle_without_verified_query_or_ipn(started, monkeypatch):
    client, public, order_id, _, _, callback, _ = started
    monkeypatch.setattr(gateway, "_post", lambda *_: {"vnp_ResponseCode": "99"})
    assert public.get(RETURN, query_string=_sign_pay(callback)).status_code == 303
    assert client.post(f"/api/payment/gateway/{order_id}/reconcile", json={}, headers=CSRF).status_code == 502
    assert _order_state(client, order_id) == "PENDING_PAYMENT"
