"""Contract tests: fake transport only, no requests to live sandbox."""
from contextlib import closing
import hashlib
import hmac
import json
import pytest
from database.db import get_db_connection, sp_process_payment_webhook
from services import official_gateway as gw
from test_customer_payment_resume import _customer, _order, _stock, _pay

HEADERS={"X-CSRF-Token":"payment-test-csrf"}
def configure(monkeypatch):
    for k,v in {"APP_ENV":"development","AURA_GATEWAY_ENABLED":"1",
                "AURA_GATEWAY_CALLBACK_BASE":"https://merchant.example.test",
                "AURA_GATEWAY_FRONTEND_URL":"http://127.0.0.1:5173",
                "AURA_MOMO_PARTNER_CODE":"MOCK","AURA_MOMO_ACCESS_KEY":"access",
                "AURA_MOMO_SECRET_KEY":"secret","AURA_ZALOPAY_APP_ID":"123",
                "AURA_ZALOPAY_KEY1":"key1","AURA_ZALOPAY_KEY2":"key2"}.items():
        monkeypatch.setenv(k,v)

def sign(key,s):
    return hmac.new(key.encode(),s.encode(),hashlib.sha256).hexdigest()

@pytest.mark.parametrize("provider",["momo","zalopay"])
def test_create_query_exclusive_and_idempotent(monkeypatch,provider):
    configure(monkeypatch)
    client,uid=_customer()
    other,_=_customer()
    order,variant,before=_order(uid)
    path="/api/payment/gateway/"+str(order["order_id"])
    calls=[]
    def transport(p,action,body):
        calls.append(action)
        assert p==provider
        if action=="create":
            assert body["amount"]==order["total_amount"]
            if p=="momo":
                raw="accessKey=access&amount={amount}&extraData={extraData}&ipnUrl={ipnUrl}&orderId={orderId}&orderInfo={orderInfo}&partnerCode={partnerCode}&redirectUrl={redirectUrl}&requestId={requestId}&requestType={requestType}".format(**body)
                assert body["signature"]==sign("secret",raw)
                return {**{k:body[k] for k in ("partnerCode","orderId","requestId","amount")},"resultCode":0,
                        "payUrl":"https://test-payment.momo.vn/v2/gateway/pay?id=test","qrCodeUrl":"sandbox-test-payload"}
            raw="|".join(str(body[k]) for k in ("app_id","app_trans_id","app_user","amount","app_time","embed_data","item"))
            assert body["mac"]==sign("key1",raw)
            # Older/specific merchant responses may contain only the hosted URL.
            return {"return_code":1,"order_url":"https://sbgateway.zalopay.vn/pay?id=test"}
        if p=="momo":
            raw="accessKey=access&orderId={orderId}&partnerCode={partnerCode}&requestId={requestId}".format(**body)
            assert body["signature"]==sign("secret",raw)
            return {**{k:body[k] for k in ("partnerCode","orderId","requestId")},"resultCode":0,"amount":int(order["total_amount"]),"transId":987}
        assert body["mac"]==sign("key1",f"123|{body['app_trans_id']}|key1")
        return {"return_code":1,"is_processing":False,"amount":int(order["total_amount"]),"zp_trans_id":987}
    monkeypatch.setattr(gw,"_post",transport)
    assert other.get(path).status_code==404
    assert client.post(path+"/start",json={"provider":provider}).status_code==403
    assert other.post(path+"/start",json={"provider":provider},headers=HEADERS).status_code==404
    r=client.post(path+"/start",json={"provider":provider,"amount":1},headers=HEADERS)
    assert r.status_code==200,r.json
    assert r.json["gateway"]["qr_image"].startswith("data:image/svg+xml;base64,")
    assert client.post(path+"/start",json={"provider":provider},headers=HEADERS).status_code==200
    assert calls==["create"]
    assert client.post(path+"/start",json={"provider":"zalopay" if provider=="momo" else "momo"},headers=HEADERS).status_code==409
    assert not sp_process_payment_webhook(order["transaction_code"],"SUCCESS",customer_user_id=uid)["success"]
    assert not sp_process_payment_webhook(order["transaction_code"],"CANCELLED",customer_user_id=uid)["success"]
    assert _pay(client,order,"visa_success").status_code!=200
    assert _stock(variant)==before-1
    assert client.get("/payment/gateway/return/"+str(order["order_id"])+"?resultCode=0").status_code==303
    assert client.get("/api/customer/orders/"+str(order["order_id"])).json["order"]["status"]=="PENDING_PAYMENT"
    assert client.post(path+"/reconcile",json={},headers=HEADERS).json["verified"] is True
    assert client.post(path+"/reconcile",json={},headers=HEADERS).json["verified"] is True
    assert calls==["create","query"]
    assert client.get("/api/customer/orders/"+str(order["order_id"])).json["order"]["status"]=="PAID"
    assert _stock(variant)==before-1

def test_timeout_lock_and_invalid_callback(monkeypatch):
    configure(monkeypatch)
    client,uid=_customer()
    order,variant,before=_order(uid)
    path="/api/payment/gateway/"+str(order["order_id"])
    calls=[]
    def fail(*args):
        calls.append(1)
        raise gw.GatewayError("Timeout",502)
    monkeypatch.setattr(gw,"_post",fail)
    assert client.post(path+"/start",json={"provider":"zalopay"},headers=HEADERS).status_code==502
    assert client.post(path+"/start",json={"provider":"zalopay"},headers=HEADERS).json["gateway"]["state"]=="UNKNOWN"
    assert len(calls)==1
    assert client.post("/payment/gateway/callback/zalopay",json={"data":"{}","mac":"wrong"}).json["return_code"]==-1
    with closing(get_db_connection()) as conn:
        row=dict(conn.execute("SELECT * FROM gateway_attempts WHERE order_id=?",(order["order_id"],)).fetchone())
    data=json.dumps({"app_id":123,"app_trans_id":row["provider_order_id"],"amount":row["amount"]+1,"zp_trans_id":9})
    assert client.post("/payment/gateway/callback/zalopay",json={"data":data,"mac":sign("key2",data),"type":1}).json["return_code"]!=1
    assert _stock(variant)==before-1
    data=json.dumps({"app_id":123,"app_trans_id":row["provider_order_id"],"amount":row["amount"],"zp_trans_id":9})
    for _ in range(2):
        assert client.post("/payment/gateway/callback/zalopay",json={"data":data,"mac":sign("key2",data),"type":1}).json["return_code"]==1
    assert client.get("/api/customer/orders/"+str(order["order_id"])).json["order"]["status"]=="PAID"
    assert _stock(variant)==before-1

def test_disabled_and_non_sandbox_url(monkeypatch):
    monkeypatch.delenv("AURA_GATEWAY_ENABLED",raising=False)
    client,uid=_customer()
    order,_,_=_order(uid)
    path="/api/payment/gateway/"+str(order["order_id"])
    assert client.get(path).json["available"]==[]
    assert client.post(path+"/start",json={"provider":"momo"},headers=HEADERS).status_code==503
    for url in ["https://payment.momo.vn/pay","https://test-payment.momo.vn.evil.test","https://test-payment.momo.vn@evil.test"]:
        with pytest.raises(gw.GatewayError):
            gw._url("momo",url)

def test_momo_signed_ipn_duplicate_and_wrong_amount(monkeypatch):
    configure(monkeypatch)
    client,uid=_customer()
    order,variant,before=_order(uid)
    path="/api/payment/gateway/"+str(order["order_id"])
    def transport(provider,action,body):
        assert provider=="momo" and action=="create"
        return {**{k:body[k] for k in ("partnerCode","orderId","requestId","amount")},
                "resultCode":0,"payUrl":"https://test-payment.momo.vn/v2/gateway/pay?id=test"}
    monkeypatch.setattr(gw,"_post",transport)
    r=client.post(path+"/start",json={"provider":"momo"},headers=HEADERS)
    assert r.status_code==200 and r.json["gateway"]["qr_image"] is None
    with closing(get_db_connection()) as conn:
        row=dict(conn.execute("SELECT * FROM gateway_attempts WHERE order_id=?",(order["order_id"],)).fetchone())
    data={"amount":row["amount"],"extraData":"","message":"Success","orderId":row["provider_order_id"],
          "orderInfo":"AURA sandbox "+row["provider_order_id"],"orderType":"momo_wallet","partnerCode":"MOCK",
          "payType":"qr","requestId":row["request_id"],"responseTime":123456789,"resultCode":0,"transId":123}
    def signature(payload):
        raw=("accessKey=access&amount={amount}&extraData={extraData}&message={message}&orderId={orderId}"
             "&orderInfo={orderInfo}&orderType={orderType}&partnerCode={partnerCode}&payType={payType}"
             "&requestId={requestId}&responseTime={responseTime}&resultCode={resultCode}&transId={transId}").format(**payload)
        return sign("secret",raw)
    endpoint="/payment/gateway/callback/momo"
    assert client.post(endpoint,json={**data,"signature":"wrong"}).status_code==403
    wrong={**data,"amount":data["amount"]+1}
    assert client.post(endpoint,json={**wrong,"signature":signature(wrong)}).status_code==409
    assert client.get("/api/customer/orders/"+str(order["order_id"])).json["order"]["status"]=="PENDING_PAYMENT"
    for _ in range(2):
        assert client.post(endpoint,json={**data,"signature":signature(data)}).status_code==204
    assert client.get("/api/customer/orders/"+str(order["order_id"])).json["order"]["status"]=="PAID"
    assert _stock(variant)==before-1
