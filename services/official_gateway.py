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
import os
import re
import secrets
import sqlite3
import time
from urllib.parse import urlsplit, urlencode
from urllib.request import Request, build_opener, HTTPRedirectHandler

from database.db import get_db_connection

HOSTS = {
    "momo": ("test-payment.momo.vn",),
    "zalopay": ("sbgateway.zalopay.vn", "sandbox.zalopay.com.vn"),
}
ENDPOINTS = {
    "momo": "https://test-payment.momo.vn/v2/gateway/api/",
    "zalopay": "https://sb-openapi.zalopay.vn/v2/",
}
NAMES = {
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

def mock_mode():
    return os.environ.get("PAYMENT_MODE", "momo_sandbox") == "mock"

def configuration(provider):
    if mock_mode():
        secret=os.environ.get("AURA_MOCK_SECRET", "").strip()
        if provider!="momo" or os.environ.get("APP_ENV")!="development" or len(secret)<32:
            return None
        return {"merchant":"AURA_LOCAL_MOCK","key1":"aura-mock-access","key2":secret,
                "callback":"http://127.0.0.1:5000","frontend":"http://127.0.0.1:5173"}
    if provider not in NAMES or os.environ.get("APP_ENV") != "development" or os.environ.get("AURA_GATEWAY_ENABLED") != "1":
        return None
    merchant, key1, key2 = (os.environ.get(n, "").strip() for n in NAMES[provider])
    callback = _origin(os.environ.get("AURA_GATEWAY_CALLBACK_BASE", ""))
    frontend = _origin(os.environ.get("AURA_GATEWAY_FRONTEND_URL", "http://127.0.0.1:5173"), local=True)
    if not all((merchant, key1, key2, callback, frontend)):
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
        if (mock_mode() and provider=="momo" and u.scheme=="http" and u.netloc=="127.0.0.1:5001"
                and re.fullmatch(r"/pay/[a-f0-9]{64}",u.path) and not u.query and not u.fragment):
            return value
        if not mock_mode() and u.scheme=="https" and u.hostname in HOSTS[provider] and not u.username and not u.password and u.port in (None,443):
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
    # MoMo uses JSON. Neither transport follows redirects.
    data = urlencode(payload).encode() if provider=="zalopay" else json.dumps(payload,ensure_ascii=False).encode()
    content_type = "application/x-www-form-urlencoded" if provider=="zalopay" else "application/json"
    endpoint="http://127.0.0.1:5001/api/" if mock_mode() and provider=="momo" else ENDPOINTS[provider]
    req = Request(endpoint+action, data=data,
                  headers={"Content-Type":content_type,"Accept":"application/json"}, method="POST")
    try:
        with build_opener(_NoRedirect()).open(req, timeout=35) as response:
            raw=response.read(262145)
        if len(raw)>262144:
            raise ValueError("oversize")
        result=json.loads(raw)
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
    return {"provider":row["provider"],"state":row["state"],"amount":row["amount"],"result_code":row.get("result_code"),"mode":"mock" if row["merchant_id"]=="AURA_LOCAL_MOCK" else "momo_sandbox",
            "pay_url":_url(row["provider"],row["pay_url"]) if opened and row["pay_url"] else None,
            "qr_image":_qr(row["qr_payload"]) if opened else None}

def read_state(order_id, uid):
    with closing(get_db_connection()) as conn:
        conn.execute("BEGIN")
        _owned(conn,order_id,uid)
        row=_attempt(conn,order_id)
        return {"available":[p for p in ("momo",) if configuration(p)],"mode":"mock" if mock_mode() else "momo_sandbox","gateway":public_attempt(row)}

def _create_payload(row, cfg, method="captureWallet"):
    provider=row["provider"]
    ident=row["provider_order_id"]
    redirect=cfg["callback"]+"/payment/gateway/return/"+str(row["order_id"])
    callback=cfg["callback"]+"/payment/gateway/callback/"+provider
    if provider=="momo":
        p={"partnerCode":cfg["merchant"],"requestId":row["request_id"],"amount":row["amount"],
           "orderId":ident,"orderInfo":"AURA sandbox "+ident,"redirectUrl":redirect,"ipnUrl":callback,
           "requestType":method,"extraData":"","autoCapture":True,"lang":"vi"}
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

def start(order_id, uid, provider, method="captureWallet"):
    if provider != "momo" or method not in ("captureWallet", "payWithATM", "payWithCC"):
        raise GatewayError("Nhà cung cấp không hợp lệ.",400)
    cfg=configuration(provider)
    if not cfg:
        raise GatewayError("Sandbox chưa được cấu hình.",503)
    if mock_mode():
        try:
            with build_opener(_NoRedirect()).open("http://127.0.0.1:5001/health",timeout=3) as response:
                if response.status!=200:
                    raise OSError("mock unavailable")
        except OSError:
            raise GatewayError("Hãy khởi động máy chủ thanh toán ở cổng 5001.",503) from None
    # Check QR dependency before making a persistent reservation.
    import qrcode
    with closing(get_db_connection()) as conn:
        with conn:
            conn.execute("BEGIN IMMEDIATE")
            order=_owned(conn,order_id,uid)
            previous=_attempt(conn,order_id)
            if previous:
                if previous["provider"]!=provider or previous["merchant_id"]!=cfg["merchant"]:
                    raise GatewayError("Đơn đã có giao dịch sandbox khác. Hãy đối soát giao dịch đó.")
                return public_attempt(previous)
            amount=order["amount"]
            if (order["order_status"]!="PENDING_PAYMENT" or order["payment_status"]!="PENDING"
                or amount!=order["total_amount"] or not 1000<=amount<=50000000 or int(amount)!=amount):
                raise GatewayError("Đơn hoặc số tiền không hợp lệ cho sandbox (1.000–50.000.000 đ).")
            suffix=secrets.token_hex(12)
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
        response=_post(provider,"create",_create_payload(row,cfg,method))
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

def _settle(row, amount, transaction_id):
    if type(amount) is not int or amount!=row["amount"] or type(transaction_id) is not int or transaction_id<=0:
        raise GatewayError("Kết quả sandbox không khớp số tiền hoặc mã giao dịch.",409)
    try:
        with closing(get_db_connection()) as conn:
            with conn:
                conn.execute("BEGIN IMMEDIATE")
                current=_attempt(conn,row["order_id"])
                if not current or current["provider_order_id"]!=row["provider_order_id"]:
                    raise GatewayError("Không tìm thấy giao dịch sandbox.",404)
                if current.get("result_code") in (1001,1005,1006,1010,1011):
                    raise GatewayError("Giao dịch đã thất bại; cần đối soát thủ công nếu có kết quả mâu thuẫn.")
                if current["state"]=="VERIFIED":
                    if current["provider_transaction_id"]!=str(transaction_id):
                        raise GatewayError("Mã giao dịch xác nhận bị xung đột.")
                    return
                conn.execute("UPDATE gateway_attempts SET state='VERIFIED',result_code=0,provider_transaction_id=? WHERE order_id=?",
                             (str(transaction_id),row["order_id"]))
                p=conn.execute("UPDATE payments SET status='SUCCESS' WHERE transaction_code=? AND status='PENDING' AND amount=?",
                               (row["transaction_code"],amount))
                o=conn.execute("UPDATE orders SET status='PAID' WHERE id=? AND status='PENDING_PAYMENT' AND total_amount=?",
                               (row["order_id"],amount))
                if p.rowcount!=1 or o.rowcount!=1:
                    raise GatewayError("Trạng thái đơn không phù hợp; cần đối soát thủ công.")
    except sqlite3.IntegrityError:
        raise GatewayError("Kết quả sandbox xung đột với dữ liệu giao dịch.") from None

def _insufficient(row, amount, code=1001):
    """Only an authenticated final provider result can release the reservation."""
    if code!=1001 and (row["merchant_id"]!="AURA_LOCAL_MOCK" or code not in (1005,1006,1010,1011)):
        raise GatewayError("Mã thất bại không hợp lệ.",409)
    if type(amount) is not int or amount != row["amount"]:
        raise GatewayError("Số tiền giao dịch không khớp.",409)
    with closing(get_db_connection()) as conn:
        with conn:
            conn.execute("BEGIN IMMEDIATE")
            current=_attempt(conn,row["order_id"])
            if not current or current["provider_order_id"]!=row["provider_order_id"]:
                raise GatewayError("Không tìm thấy giao dịch.",404)
            if current.get("result_code") in (1001,1005,1006,1010,1011):
                if current["result_code"]!=code:
                    raise GatewayError("Kết quả thanh toán mâu thuẫn.",409)
                return
            if current["state"]=="VERIFIED":
                raise GatewayError("Kết quả thanh toán mâu thuẫn.",409)
            conn.execute("UPDATE gateway_attempts SET state='UNKNOWN',result_code=?,pay_url=NULL,qr_payload=NULL WHERE order_id=?",(code,row["order_id"]))
            p=conn.execute("UPDATE payments SET status='FAILED' WHERE transaction_code=? AND status='PENDING' AND amount=?",(row["transaction_code"],amount))
            o=conn.execute("UPDATE orders SET status='CANCELLED' WHERE id=? AND status='PENDING_PAYMENT' AND total_amount=?",(row["order_id"],amount))
            if p.rowcount!=1 or o.rowcount!=1:
                raise GatewayError("Trạng thái đơn không phù hợp.",409)
            conn.execute("""UPDATE product_variants SET stock_quantity=stock_quantity+
                (SELECT SUM(quantity) FROM order_items WHERE order_id=? AND variant_id=product_variants.id)
                WHERE id IN (SELECT variant_id FROM order_items WHERE order_id=?)""",(row["order_id"],row["order_id"]))

def reconcile(order_id,uid):
    with closing(get_db_connection()) as conn:
        _owned(conn,order_id,uid)
        row=_attempt(conn,order_id)
    if not row:
        raise GatewayError("Đơn chưa có giao dịch sandbox.",404)
    if row["state"]=="VERIFIED":
        return {"verified":True}
    if row.get("result_code") in (1001,1005,1006,1010,1011):
        return {"verified":False,"result_code":row["result_code"]}
    provider=row["provider"]
    cfg=configuration(provider)
    if not cfg or cfg["merchant"]!=row["merchant_id"]:
        raise GatewayError("Thiếu cấu hình merchant ban đầu để đối soát.",503)
    if provider=="momo":
        p={"partnerCode":cfg["merchant"],"orderId":row["provider_order_id"],"requestId":secrets.token_hex(16),"lang":"vi"}
        p["signature"]=_signed({**p,"accessKey":cfg["key1"]},("accessKey","orderId","partnerCode","requestId"),cfg["key2"])
        result=_post(provider,"query",p)
        if result.get("partnerCode")!=cfg["merchant"] or result.get("orderId")!=p["orderId"] or result.get("requestId")!=p["requestId"]:
            raise GatewayError("Phản hồi đối soát không khớp giao dịch.",502)
        if type(result.get("resultCode")) is int and result["resultCode"]==0:
            _settle(row,result.get("amount"),result.get("transId"))
            return {"verified":True}
        if type(result.get("resultCode")) is int and (result["resultCode"]==1001 or (mock_mode() and result["resultCode"] in (1005,1006,1010,1011))):
            _insufficient(row,result.get("amount"),result["resultCode"])
            return {"verified":False,"result_code":result["resultCode"]}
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
        elif type(data.get("resultCode")) is int and (data["resultCode"]==1001 or (mock_mode() and data["resultCode"] in (1005,1006,1010,1011))):
            _insufficient(row,data.get("amount"),data["resultCode"])
    else:
        # Signed order callback is issued on successful deduction.
        _settle(row,data.get("amount"),data.get("zp_trans_id"))
