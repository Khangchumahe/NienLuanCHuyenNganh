"""Opt-in, sandbox-only hosted payments. No production hosts or client secrets.

The provider's authenticated server response, never a browser return parameter,
settles the reserved order. Ambiguous/failed attempts stay locked for review.
"""
import base64
from contextlib import closing
from datetime import datetime, timedelta, timezone
import hashlib
import hmac
import io
import json
import logging
import os
import re
import secrets
import sqlite3
import time
from urllib.parse import parse_qs, urlsplit, urlencode
from urllib.request import Request, build_opener, HTTPRedirectHandler

from database.db import get_db_connection
from services import vnpay

logger = logging.getLogger(__name__)

HOSTS = {
    "vnpay": (vnpay.HOST,),
    "momo": ("test-payment.momo.vn",),
    "zalopay": ("sbgateway.zalopay.vn", "sandbox.zalopay.com.vn"),
}
ENDPOINTS = {
    "vnpay": vnpay.QUERY_URL,
    "momo": "https://test-payment.momo.vn/v2/gateway/api/",
    "zalopay": "https://sb-openapi.zalopay.vn/v2/",
}
NAMES = {
    "vnpay": ("AURA_VNPAY_TMN_CODE", "AURA_VNPAY_HASH_SECRET"),
    "momo": ("AURA_MOMO_PARTNER_CODE", "AURA_MOMO_ACCESS_KEY", "AURA_MOMO_SECRET_KEY"),
    "zalopay": ("AURA_ZALOPAY_APP_ID", "AURA_ZALOPAY_KEY1", "AURA_ZALOPAY_KEY2"),
}

class GatewayError(Exception):
    def __init__(self, message, status=409):
        super().__init__(message)
        self.status = status

def _origin(value, local=False):
    try:
        u = urlsplit(value)
        if (u.username or u.password or u.query or u.fragment or u.path not in ("", "/")
                or not u.hostname):
            return None
        if local and u.scheme == "http" and u.hostname in ("127.0.0.1", "localhost") and u.port:
            return value.rstrip("/")
        if u.scheme == "https" and u.port in (None, 443):
            return value.rstrip("/")
    except ValueError:
        pass
    return None

def _vnpay_configuration():
    if os.environ.get("APP_ENV") != "development" or os.environ.get("AURA_GATEWAY_ENABLED") != "1":
        return None, "Đặt APP_ENV=development và AURA_GATEWAY_ENABLED=1 trong .env của Flask."
    local = os.environ.get("AURA_VNPAY_LOCAL_ONLY") == "1"
    if local:
        # app.py binds to this loopback endpoint in development.
        callback = "http://127.0.0.1:5000"
    else:
        callback = _origin(os.environ.get("AURA_GATEWAY_CALLBACK_BASE", ""))
        host = (urlsplit(callback).hostname or "") if callback else ""
        if not re.fullmatch(r"[a-z0-9][a-z0-9.-]*\.[a-z][a-z0-9-]+", host) or len(callback + vnpay.RETURN_PATH) > 255:
            return None, "Đặt AURA_GATEWAY_CALLBACK_BASE thành địa chỉ HTTPS của tunnel, không dùng tên miền mẫu."
    frontend = _origin(os.environ.get("AURA_GATEWAY_FRONTEND_URL", "http://127.0.0.1:5173"), local=True)
    if not frontend or (local and urlsplit(frontend).hostname not in ("127.0.0.1", "localhost")):
        return None, "Kiểm tra AURA_GATEWAY_FRONTEND_URL trong .env của Flask."
    merchant, secret = (os.environ.get(n, "").strip() for n in NAMES["vnpay"])
    if not re.fullmatch(r"[A-Za-z0-9]{8}", merchant) or not secret:
        return None, "Điền AURA_VNPAY_TMN_CODE và AURA_VNPAY_HASH_SECRET trong .env của Flask."
    try:
        query_ip = vnpay.normalized_ip(os.environ.get("AURA_VNPAY_QUERY_IP"))
    except ValueError:
        return None, "Kiểm tra địa chỉ IP trong AURA_VNPAY_QUERY_IP."
    return {"merchant": merchant, "secret": secret, "callback": callback,
            "frontend": frontend, "query_ip": query_ip, "local": local}, None


def configuration(provider):
    if provider == "vnpay":
        return _vnpay_configuration()[0]
    if provider not in NAMES or os.environ.get("APP_ENV") != "development" or os.environ.get("AURA_GATEWAY_ENABLED") != "1":
        return None
    callback = _origin(os.environ.get("AURA_GATEWAY_CALLBACK_BASE", ""))
    frontend = _origin(os.environ.get("AURA_GATEWAY_FRONTEND_URL", "http://127.0.0.1:5173"), local=True)
    if not callback or not frontend:
        return None

    merchant, key1, key2 = (os.environ.get(n, "").strip() for n in NAMES[provider])
    if not all((merchant, key1, key2)):
        return None
    if provider == "zalopay" and (not merchant.isascii() or not merchant.isdigit() or not 0 < int(merchant) < 2**31):
        return None
    return {"merchant": merchant, "key1": key1, "key2": key2, "callback": callback, "frontend": frontend}

def _mac(key, value):
    return hmac.new(key.encode(), value.encode(), hashlib.sha256).hexdigest()

def _signed(data, keys, key):
    return _mac(key, "&".join(f"{k}={data[k]}" for k in keys))

def _url(provider, value):
    if not isinstance(value, str) or len(value)>12000 or any(ord(c)<32 or c=="\\" for c in value):
        raise GatewayError("Cổng sandbox không trả URL thanh toán hợp lệ.", 502)
    try:
        u = urlsplit(value)
        if u.scheme=="https" and u.hostname in HOSTS[provider] and not u.username and not u.password and u.port in (None,443):
            if provider != "vnpay" or (u.path == vnpay.PAY_PATH and not u.fragment):
                return value
    except ValueError:
        pass
    raise GatewayError("URL trả về không thuộc cổng sandbox cho phép.", 502)

class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None

def _post(provider, action, payload):
    # Fixed provider endpoints, TLS certificate verification, no redirects/retries.
    # ZaloPay's documented quickstart uses form-encoded create/query;
    # MoMo and VNPay use JSON. The transport does not follow redirects.
    data = urlencode(payload).encode() if provider=="zalopay" else json.dumps(payload,ensure_ascii=False).encode()
    content_type = "application/x-www-form-urlencoded" if provider=="zalopay" else "application/json"
    endpoint = ENDPOINTS[provider] if provider == "vnpay" else ENDPOINTS[provider] + action
    req = Request(endpoint, data=data,
                  headers={"Content-Type":content_type,"Accept":"application/json"}, method="POST")
    try:
        with build_opener(_NoRedirect()).open(req, timeout=35) as response:
            raw=response.read(262145)
        if len(raw)>262144:
            raise ValueError("oversize")
        # Preserve VNPay's decimal token exactly for response HMAC verification.
        result = json.loads(raw, parse_float=str) if provider == "vnpay" else json.loads(raw)
        if not isinstance(result,dict):
            raise ValueError("not object")
        return result
    except (OSError, ValueError, TimeoutError):
        raise GatewayError("Chưa xác nhận được phản hồi sandbox. Không tạo giao dịch mới; hãy đối soát lại.",502) from None

def _owned(conn, order_id, uid):
    row=conn.execute("""SELECT o.id,o.status AS order_status,o.total_amount,p.transaction_code,
                        p.status AS payment_status,p.amount
                        FROM orders o JOIN customer_order_links l ON l.order_id=o.id
                        JOIN payments p ON p.order_id=o.id WHERE o.id=? AND l.user_id=?""",(order_id,uid)).fetchone()
    if not row:
        raise GatewayError("Không tìm thấy đơn hàng.",404)
    return row

def _attempt(conn, order_id):
    row=conn.execute("SELECT * FROM gateway_attempts WHERE order_id=?",(order_id,)).fetchone()
    return dict(row) if row else None

def _qr(payload):
    if not payload:
        return None
    import qrcode
    from qrcode.image.svg import SvgPathImage
    stream=io.BytesIO()
    qrcode.make(payload,image_factory=SvgPathImage,box_size=8,border=4).save(stream)
    return "data:image/svg+xml;base64,"+base64.b64encode(stream.getvalue()).decode("ascii")

def public_attempt(row):
    if not row:
        return None
    # Do not return raw provider responses, keys, or callback data.
    cfg=configuration(row["provider"])
    opened=row["state"]=="OPEN" and cfg and cfg["merchant"]==row["merchant_id"]
    state = row["state"]
    if row["provider"] == "vnpay" and state == "OPEN":
        if vnpay.expired(row["provider_created_at"]):
            state, opened = "UNKNOWN", False
        elif opened and row["pay_url"]:
            return_urls = parse_qs(urlsplit(row["pay_url"]).query).get("vnp_ReturnUrl")
            if return_urls != [cfg["callback"] + vnpay.RETURN_PATH]:
                state, opened = "UNKNOWN", False
    result = {"provider":row["provider"],"state":state,"amount":row["amount"],
              "pay_url":_url(row["provider"],row["pay_url"]) if opened and row["pay_url"] else None,
              "qr_image":_qr(row["qr_payload"]) if opened else None}
    if row["provider"] == "vnpay" and state == "FAILED" and cfg and cfg["merchant"] == row["merchant_id"]:
        result["retry_ref"] = row["provider_order_id"]
    return result

def read_state(order_id, uid):
    with closing(get_db_connection()) as conn:
        conn.execute("BEGIN")
        _owned(conn,order_id,uid)
        row=_attempt(conn,order_id)
        vnpay_config, setup_error = _vnpay_configuration()
        available = [provider for provider in ("momo", "zalopay") if configuration(provider)]
        if vnpay_config:
            available.insert(0, "vnpay")
        return {"available": available, "gateway": public_attempt(row),
                "vnpay_setup_error": setup_error, "vnpay_local": bool(vnpay_config and vnpay_config["local"])}

def _create_payload(row, cfg):
    provider=row["provider"]
    ident=row["provider_order_id"]
    redirect=cfg["callback"]+"/payment/gateway/return/"+str(row["order_id"])
    callback=cfg["callback"]+"/payment/gateway/callback/"+provider
    if provider=="momo":
        p={"partnerCode":cfg["merchant"],"requestId":row["request_id"],"amount":row["amount"],
           "orderId":ident,"orderInfo":"AURA sandbox "+ident,"redirectUrl":redirect,"ipnUrl":callback,
           "requestType":"captureWallet","extraData":"","autoCapture":True,"lang":"vi"}
        p["signature"]=_signed({**p,"accessKey":cfg["key1"]},
            ("accessKey","amount","extraData","ipnUrl","orderId","orderInfo","partnerCode","redirectUrl","requestId","requestType"),cfg["key2"])
        return p
    p={"app_id":int(cfg["merchant"]),"app_trans_id":ident,"app_user":"AURA-sandbox",
       "amount":row["amount"],"app_time":int(time.time()*1000),
       "embed_data":json.dumps({"redirecturl":redirect,"preferred_payment_method":["zalopay_wallet"]},separators=(",",":")),
       "item":"[]","description":"AURA sandbox "+ident,"bank_code":"","callback_url":callback,
       "expire_duration_seconds":900}
    p["mac"]=_mac(cfg["key1"],"|".join(str(p[k]) for k in ("app_id","app_trans_id","app_user","amount","app_time","embed_data","item")))
    return p

def _archived_vnpay(conn, merchant_id, reference):
    return conn.execute("""SELECT *, 'vnpay' AS provider FROM vnpay_failed_attempts
        WHERE merchant_id=? AND provider_order_id=?""", (merchant_id, reference)).fetchone()


def _reopen_vnpay_order(conn, order, previous, uid):
    if order["order_status"] != "CANCELLED" or order["payment_status"] != "FAILED":
        raise GatewayError("Đơn chưa đủ điều kiện để thanh toán lại.")
    order_id = order["id"]
    max_pending = int(os.environ.get("MAX_PENDING_ORDERS_PER_USER", "3"))
    pending = conn.execute("""SELECT COUNT(*) FROM customer_order_links l
        JOIN orders o ON o.id=l.order_id WHERE l.user_id=? AND o.status='PENDING_PAYMENT'""",
        (uid,)).fetchone()[0]
    if pending >= max_pending:
        raise GatewayError(f"Bạn chỉ được có tối đa {max_pending} đơn chờ thanh toán cùng lúc.")

    items = conn.execute("""SELECT variant_id, SUM(quantity) AS quantity FROM order_items
        WHERE order_id=? GROUP BY variant_id""", (order_id,)).fetchall()
    if not items:
        raise GatewayError("Đơn hàng không còn sản phẩm để thanh toán lại.")
    for item in items:
        stock = conn.execute("""UPDATE product_variants SET stock_quantity=stock_quantity-?
            WHERE id=? AND stock_quantity>=? AND EXISTS (SELECT 1 FROM products
                WHERE id=product_variants.product_id AND is_published=1)""",
            (item["quantity"], item["variant_id"], item["quantity"]))
        if stock.rowcount != 1:
            raise GatewayError("Một sản phẩm đã hết hàng hoặc ngừng bán. Không thể thanh toán lại đơn.")

    conn.execute("""INSERT INTO vnpay_failed_attempts (
        provider_order_id, order_id, merchant_id, amount, provider_transaction_id, provider_created_at
    ) VALUES (?, ?, ?, ?, ?, ?)""", (
        previous["provider_order_id"], order_id, previous["merchant_id"], previous["amount"],
        previous["provider_transaction_id"], previous["provider_created_at"],
    ))
    # The previous attempt must stay in history. Removing the active row here
    # lets the payment/order guards accept reopening inside the same transaction.
    conn.execute("DELETE FROM gateway_attempts WHERE order_id=?", (order_id,))
    conn.execute("UPDATE payments SET status='PENDING' WHERE transaction_code=?", (order["transaction_code"],))
    conn.execute("UPDATE orders SET status='PENDING_PAYMENT' WHERE id=?", (order_id,))


def start(order_id, uid, provider, *, client_ip=None, retry_ref=None):
    if provider not in NAMES:
        raise GatewayError("Nhà cung cấp không hợp lệ.",400)
    if retry_ref is not None and (provider != "vnpay" or not isinstance(retry_ref, str)
                                  or not re.fullmatch(r"[0-9a-f]{24}", retry_ref)):
        raise GatewayError("Mã giao dịch VNPay để thử lại không hợp lệ.", 400)
    if provider == "vnpay":
        cfg, setup_error = _vnpay_configuration()
        if not cfg:
            raise GatewayError(setup_error, 503)
    else:
        cfg = configuration(provider)
        if not cfg:
            raise GatewayError("Sandbox chưa được cấu hình.", 503)
    # Check QR dependency before making a persistent reservation.
    if provider != "vnpay":
        import qrcode
    with closing(get_db_connection()) as conn:
        with conn:
            conn.execute("BEGIN IMMEDIATE")
            order=_owned(conn,order_id,uid)
            previous = _attempt(conn, order_id)
            retry = retry_ref is not None
            if previous and previous["provider"] != provider:
                raise GatewayError("Đơn đã có giao dịch sandbox khác. Hãy đối soát giao dịch đó.")
            if previous and not retry:
                return public_attempt(previous)
            if retry:
                if not previous or previous["merchant_id"] != cfg["merchant"]:
                    raise GatewayError("Không tìm thấy giao dịch VNPay ban đầu để thử lại.")
                if previous["provider_order_id"] != retry_ref:
                    archived = _archived_vnpay(conn, cfg["merchant"], retry_ref)
                    if archived and archived["order_id"] == order_id and previous["state"] == "OPEN":
                        return public_attempt(previous)
                    raise GatewayError("Giao dịch đã thay đổi. Hãy tải lại trạng thái đơn.")
                if previous["state"] != "FAILED":
                    raise GatewayError("VNPay chưa xác nhận giao dịch trước thất bại. Hãy kiểm tra kết quả sandbox.")
            elif order["order_status"] != "PENDING_PAYMENT" or order["payment_status"] != "PENDING":
                raise GatewayError("Đơn chưa ở trạng thái chờ thanh toán.")

            amount = order["amount"]
            minimum = 5000 if provider == "vnpay" else 1000
            if amount != order["total_amount"] or not minimum <= amount <= 50000000 or int(amount) != amount:
                raise GatewayError(f"Số tiền không hợp lệ cho sandbox ({minimum:,}–50.000.000 đ).")
            if retry:
                if previous["amount"] != amount:
                    raise GatewayError("Số tiền giao dịch trước không khớp với đơn.")
                _reopen_vnpay_order(conn, order, previous, uid)
            suffix=secrets.token_hex(12)
            if provider == "vnpay":
                created = vnpay.now()
                url = _url(provider, vnpay.payment_url(cfg, suffix, int(amount), created, client_ip))
                conn.execute("""INSERT INTO gateway_attempts (
                    order_id,transaction_code,provider,merchant_id,provider_order_id,
                    request_id,amount,state,pay_url,provider_created_at
                ) VALUES (?,?,'vnpay',?,?,?,?,'OPEN',?,?)""",
                    (order_id, order["transaction_code"], cfg["merchant"], suffix,
                     suffix, int(amount), url, created.strftime(vnpay.TIMESTAMP)))
                conn.execute("UPDATE payments SET payment_gateway='VNPAY_OFFICIAL_SANDBOX' WHERE transaction_code=?",
                             (order["transaction_code"],))
                return public_attempt(_attempt(conn, order_id))

            ident=("AURA-"+suffix if provider=="momo" else datetime.now(timezone(timedelta(hours=7))).strftime("%y%m%d")+"_"+suffix)
            conn.execute("""INSERT INTO gateway_attempts(order_id,transaction_code,provider,merchant_id,
                provider_order_id,request_id,amount,state) VALUES(?,?,?,?,?,?,?,'CREATING')""",
                (order_id,order["transaction_code"],provider,cfg["merchant"],ident,suffix,int(amount)))
            conn.execute("UPDATE payments SET payment_gateway=? WHERE transaction_code=?",
                         (provider.upper()+"_OFFICIAL_SANDBOX",order["transaction_code"]))
            row=_attempt(conn,order_id)
    # No network while holding SQLite locks. Never issue a second create for
    # an existing attempt, including after timeout or process restart.
    try:
        response=_post(provider,"create",_create_payload(row,cfg))
        if provider=="momo":
            if (type(response.get("resultCode")) is not int or response["resultCode"]!=0
                or response.get("partnerCode")!=cfg["merchant"] or response.get("orderId")!=ident
                or response.get("requestId")!=row["request_id"] or response.get("amount")!=row["amount"]):
                raise GatewayError("MoMo chưa xác nhận tạo giao dịch. Cần đối soát.",502)
            url=_url(provider,response.get("payUrl"))
            qr=response.get("qrCodeUrl")
        else:
            if type(response.get("return_code")) is not int or response["return_code"]!=1:
                raise GatewayError("ZaloPay chưa xác nhận tạo giao dịch. Cần đối soát.",502)
            url=_url(provider,response.get("order_url"))
            # Official dynamic QR guide explicitly allows encoding order_url.
            qr=response.get("qr_code") or url
        # Only encode provider-issued QR data, never fabricate a payment QR.
        if not isinstance(qr,str) or not 1<=len(qr.encode("utf-8"))<=1500:
            qr=None
        if qr:
            try:
                _qr(qr)
            except Exception:
                qr=None
        with closing(get_db_connection()) as conn:
            with conn:
                conn.execute("UPDATE gateway_attempts SET state='OPEN',pay_url=?,qr_payload=? WHERE order_id=? AND state='CREATING'",(url,qr,order_id))
                return public_attempt(_attempt(conn,order_id))
    except GatewayError:
        with closing(get_db_connection()) as conn:
            with conn:
                conn.execute("UPDATE gateway_attempts SET state='UNKNOWN' WHERE order_id=? AND state='CREATING'",(order_id,))
        raise

def _settle(row, amount, transaction_id, *, failed=False):
    if (type(amount) is not int or amount != row["amount"]
            or (not failed and (type(transaction_id) is not int or transaction_id <= 0))
            or (failed and row["provider"] != "vnpay")):
        raise GatewayError("Kết quả sandbox không khớp số tiền hoặc mã giao dịch.", 409)
    state, payment_status, order_status = (
        ("FAILED", "FAILED", "CANCELLED") if failed else ("VERIFIED", "SUCCESS", "PAID")
    )
    provider_id = str(transaction_id) if transaction_id else None
    try:
        with closing(get_db_connection()) as conn, conn:
            conn.execute("BEGIN IMMEDIATE")
            current = _attempt(conn, row["order_id"])
            if not current or current["provider_order_id"] != row["provider_order_id"]:
                if row["provider"] == "vnpay":
                    archived = _archived_vnpay(conn, row["merchant_id"], row["provider_order_id"])
                    if archived:
                        if failed and archived["provider_transaction_id"] == provider_id:
                            return False
                        logger.warning("Conflicting VNPay result for archived attempt on order %s", row["order_id"])
                        raise GatewayError("Kết quả VNPay xung đột với giao dịch đã lưu. Cần đối soát thủ công.")
                raise GatewayError("Không tìm thấy giao dịch sandbox.", 404)
            if current["state"] in ("VERIFIED", "FAILED"):
                if current["state"] != state or current["provider_transaction_id"] != provider_id:
                    raise GatewayError("Kết quả sandbox xung đột. Cần đối soát thủ công.")
                return False
            local_return_id = current["local_return_transaction_id"]
            if local_return_id is not None and (failed or transaction_id != local_return_id):
                logger.warning("Conflicting VNPay result for verified local return on order %s", row["order_id"])
                raise GatewayError("Kết quả VNPay xung đột với xác nhận đã nhận. Cần đối soát thủ công.")
            conn.execute("UPDATE gateway_attempts SET state=?,provider_transaction_id=? WHERE order_id=?",
                         (state, provider_id, row["order_id"]))
            payment = conn.execute("UPDATE payments SET status=? WHERE transaction_code=? AND status='PENDING' AND amount=?",
                                   (payment_status, row["transaction_code"], amount))
            order = conn.execute("UPDATE orders SET status=? WHERE id=? AND status='PENDING_PAYMENT' AND total_amount=?",
                                 (order_status, row["order_id"], amount))
            if payment.rowcount != 1 or order.rowcount != 1:
                raise GatewayError("Trạng thái đơn không phù hợp; cần đối soát thủ công.")
            if failed:
                conn.execute("""UPDATE product_variants
                    SET stock_quantity = stock_quantity + (
                        SELECT SUM(quantity) FROM order_items
                        WHERE order_id=? AND variant_id=product_variants.id)
                    WHERE id IN (SELECT variant_id FROM order_items WHERE order_id=?)""",
                    (row["order_id"], row["order_id"]))
            return True
    except sqlite3.IntegrityError:
        raise GatewayError("Kết quả sandbox xung đột với dữ liệu giao dịch.") from None


def _vnpay_result(row, data, *, query=False):
    value = data.get("vnp_Amount")
    amount = vnpay.query_amount(value) if query else vnpay.numeric(value, 12)
    if amount != row["amount"] * 100:
        raise GatewayError("Số tiền VNPay không khớp với đơn.", 422)
    transaction_id = vnpay.numeric(data.get("vnp_TransactionNo"), 15)
    code = vnpay.code(data.get("vnp_ResponseCode"))
    status = vnpay.code(data.get("vnp_TransactionStatus"))
    if code == status == "00":
        return "VERIFIED", _settle(row, row["amount"], transaction_id)
    # Confirm only documented final failures. In particular, 07 and 04 may
    # involve a debit, and an incomplete transaction can still succeed.
    if status == "02" and (query or code in {"09", "10", "11", "12", "13", "24", "51", "65", "75", "79"}):
        return "FAILED", _settle(row, row["amount"], transaction_id, failed=True)
    if not query and (code == "07" or status in {"04", "05", "06", "07", "09"}):
        with closing(get_db_connection()) as conn, conn:
            conn.execute("UPDATE gateway_attempts SET state='UNKNOWN' WHERE provider_order_id=? AND state='OPEN'",
                         (row["provider_order_id"],))
    return "UNKNOWN", False


def _record_local_vnpay_return(row, transaction_id):
    """Retain verified evidence for the authenticated order check."""
    if transaction_id is None or transaction_id <= 0:
        raise GatewayError("Thiếu mã giao dịch thành công từ VNPay.", 422)
    with closing(get_db_connection()) as conn, conn:
        conn.execute("BEGIN IMMEDIATE")
        current = _attempt(conn, row["order_id"])
        if not current or current["provider_order_id"] != row["provider_order_id"]:
            raise GatewayError("Giao dịch VNPay đã được thay thế. Cần đối soát thủ công.")
        existing = current["local_return_transaction_id"]
        if (current["state"] == "FAILED"
                or (current["state"] == "VERIFIED" and current["provider_transaction_id"] != str(transaction_id))
                or (existing is not None and existing != transaction_id)):
            raise GatewayError("Kết quả VNPay xung đột với giao dịch đã lưu. Cần đối soát thủ công.")
        if current["state"] != "VERIFIED" and existing is None:
            conn.execute("UPDATE gateway_attempts SET local_return_transaction_id=? WHERE order_id=?",
                         (transaction_id, row["order_id"]))


def vnpay_callback(params, *, settle):
    cfg = configuration("vnpay")
    if not cfg:
        raise GatewayError("VNPay Sandbox chưa được cấu hình.", 503)
    if not vnpay.verify_pay(params, cfg["secret"]) or params.get("vnp_TmnCode") != cfg["merchant"]:
        raise GatewayError("Chữ ký VNPay không hợp lệ.", 403)
    with closing(get_db_connection()) as conn:
        row = conn.execute("""SELECT * FROM gateway_attempts
            WHERE provider='vnpay' AND merchant_id=? AND provider_order_id=?""",
            (cfg["merchant"], params.get("vnp_TxnRef"))).fetchone()
        if not row:
            row = _archived_vnpay(conn, cfg["merchant"], params.get("vnp_TxnRef"))
    if not row:
        raise GatewayError("Không tìm thấy giao dịch VNPay.", 404)
    if not settle:
        if vnpay.numeric(params.get("vnp_Amount"), 12) != row["amount"] * 100:
            raise GatewayError("Số tiền VNPay không khớp với đơn.", 422)
        successful_return = params.get("vnp_ResponseCode") == params.get("vnp_TransactionStatus") == "00"
        if cfg["local"] and successful_return:
            _record_local_vnpay_return(row, vnpay.numeric(params.get("vnp_TransactionNo"), 15))
        confirmation = "?vnpay_return=1" if successful_return else ""
        return cfg["frontend"] + "/#/order/" + str(row["order_id"]) + confirmation
    return _vnpay_result(dict(row), params)


def reconcile(order_id,uid):
    with closing(get_db_connection()) as conn:
        _owned(conn,order_id,uid)
        row=_attempt(conn,order_id)
    if not row:
        raise GatewayError("Đơn chưa có giao dịch sandbox.",404)
    if row["state"]=="VERIFIED":
        return {"verified":True}
    if row["state"] == "FAILED":
        return {"verified": False, "failed": True}
    provider=row["provider"]
    cfg=configuration(provider)
    if not cfg or cfg["merchant"]!=row["merchant_id"]:
        raise GatewayError("Thiếu cấu hình merchant ban đầu để đối soát.",503)
    if provider == "vnpay":
        if cfg["local"] and row["local_return_transaction_id"] is not None:
            _settle(row, row["amount"], row["local_return_transaction_id"])
            return {"verified": True}
        payload = vnpay.query_payload(cfg, row["provider_order_id"], row["provider_created_at"])
        result = _post(provider, "query", payload)
        response_code = vnpay.code(result.get("vnp_ResponseCode"))
        if response_code == "99" or not vnpay.verify_query(result, cfg["secret"]):
            provider_message = None
            if response_code == "99":
                provider_message = vnpay.query_error_message(result.get("vnp_Message"), (
                    cfg["secret"], cfg["merchant"], row["provider_order_id"],
                    payload["vnp_RequestId"], payload["vnp_SecureHash"], result.get("vnp_SecureHash"),
                ))
            diagnostics = vnpay.query_diagnostics(
                result, cfg["merchant"], row["provider_order_id"], row["amount"],
                provider_message=provider_message,
            )
            logger.warning("VNPay QueryDR diagnostics: %s", json.dumps(diagnostics, separators=(",", ":")))
            error_codes = {
                "02": "VNPay chưa chấp nhận mã merchant (02).",
                "03": "VNPay từ chối định dạng yêu cầu đối soát (03).",
                "91": "VNPay báo chưa tìm thấy giao dịch (91).",
                "94": "VNPay báo yêu cầu đối soát trùng (94).",
                "97": "VNPay từ chối chữ ký của yêu cầu đối soát (97).",
                "99": "VNPay Sandbox báo lỗi đối soát (99). Chưa xác nhận được trạng thái giao dịch.",
            }
            message = error_codes.get(response_code) if isinstance(response_code, str) else None
            if not message:
                message = ("VNPay không gửi chữ ký trong phản hồi đối soát."
                           if not result.get("vnp_SecureHash")
                           else "Chữ ký phản hồi đối soát của VNPay không khớp.")
            raise GatewayError(message, 502)
        # QueryDR documents vnp_Command as optional in the signed response.
        if result.get("vnp_Command") not in (None, "", "querydr"):
            raise GatewayError("Phản hồi VNPay không thuộc API đối soát thanh toán.", 502)
        if response_code != "00":
            return {"verified": False}
        if result.get("vnp_TmnCode") != cfg["merchant"] or result.get("vnp_TxnRef") != row["provider_order_id"]:
            raise GatewayError("Phản hồi đối soát VNPay không khớp mã merchant hoặc mã giao dịch của đơn.", 502)
        if vnpay.code(result.get("vnp_TransactionType")) != "01":
            raise GatewayError("Phản hồi VNPay không phải giao dịch thanh toán.", 502)
        state, changed = _vnpay_result(row, result, query=True)
        return {"verified": state == "VERIFIED", "failed": state == "FAILED",
                "stock_restored": state == "FAILED" and changed}
    if provider=="momo":
        p={"partnerCode":cfg["merchant"],"orderId":row["provider_order_id"],"requestId":secrets.token_hex(16),"lang":"vi"}
        p["signature"]=_signed({**p,"accessKey":cfg["key1"]},("accessKey","orderId","partnerCode","requestId"),cfg["key2"])
        result=_post(provider,"query",p)
        if result.get("partnerCode")!=cfg["merchant"] or result.get("orderId")!=p["orderId"] or result.get("requestId")!=p["requestId"]:
            raise GatewayError("Phản hồi đối soát không khớp giao dịch.",502)
        if type(result.get("resultCode")) is int and result["resultCode"]==0:
            _settle(row,result.get("amount"),result.get("transId"))
            return {"verified":True}
    else:
        p={"app_id":int(cfg["merchant"]),"app_trans_id":row["provider_order_id"]}
        p["mac"]=_mac(cfg["key1"],f"{p['app_id']}|{p['app_trans_id']}|{cfg['key1']}")
        result=_post(provider,"query",p)
        if type(result.get("return_code")) is int and result["return_code"]==1 and result.get("is_processing") is False:
            _settle(row,result.get("amount"),result.get("zp_trans_id"))
            return {"verified":True}
    return {"verified":False}

def callback(provider, data):
    cfg=configuration(provider)
    if not cfg or not isinstance(data,dict):
        raise GatewayError("Callback không hợp lệ.",403)
    if provider=="momo":
        keys=("accessKey","amount","extraData","message","orderId","orderInfo","orderType","partnerCode","payType","requestId","responseTime","resultCode","transId")
        try:
            expected=_signed({**data,"accessKey":cfg["key1"]},keys,cfg["key2"])
        except KeyError:
            raise GatewayError("Callback thiếu trường.",400) from None
        signature=data.get("signature")
        if not isinstance(signature,str) or not re.fullmatch(r"[0-9a-f]{64}",signature) or not hmac.compare_digest(signature,expected) or data.get("partnerCode")!=cfg["merchant"]:
            raise GatewayError("Chữ ký callback không hợp lệ.",403)
        ident=data.get("orderId")
    else:
        raw,signature=data.get("data"),data.get("mac")
        if not isinstance(raw,str) or not isinstance(signature,str) or not re.fullmatch(r"[0-9a-f]{64}",signature) or not hmac.compare_digest(signature,_mac(cfg["key2"],raw)):
            raise GatewayError("MAC callback không hợp lệ.",403)
        if type(data.get("type")) is not int or data["type"]!=1:
            raise GatewayError("Chỉ nhận callback đơn hàng.",400)
        try:
            data=json.loads(raw)
        except ValueError:
            raise GatewayError("Callback JSON không hợp lệ.",400) from None
        if not isinstance(data,dict) or data.get("app_id")!=int(cfg["merchant"]):
            raise GatewayError("Callback merchant không hợp lệ.",403)
        ident=data.get("app_trans_id")
    if not isinstance(ident,str):
        raise GatewayError("Callback thiếu định danh.",400)
    with closing(get_db_connection()) as conn:
        r=conn.execute("SELECT * FROM gateway_attempts WHERE provider=? AND merchant_id=? AND provider_order_id=?",
                       (provider,cfg["merchant"],ident)).fetchone()
    if not r:
        raise GatewayError("Không tìm thấy giao dịch sandbox.",404)
    row=dict(r)
    if provider=="momo":
        if data.get("requestId")!=row["request_id"] or data.get("extraData")!="":
            raise GatewayError("Callback không khớp giao dịch.",409)
        if type(data.get("resultCode")) is int and data["resultCode"]==0:
            _settle(row,data.get("amount"),data.get("transId"))
    else:
        # Signed order callback is issued on successful deduction.
        _settle(row,data.get("amount"),data.get("zp_trans_id"))
