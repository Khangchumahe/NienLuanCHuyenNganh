"""Local gateway tests: no external provider or real payment data."""
import pytest
import mock_gateway as m

@pytest.fixture
def client(tmp_path,monkeypatch):
    monkeypatch.setattr(m,"DB",str(tmp_path/"mock.sqlite3"))
    monkeypatch.setenv("AURA_MOCK_SECRET","test-secret-"+"x"*40)
    monkeypatch.setattr(m,"notify",lambda row:True)
    m.init_db()
    return m.app.test_client()

def start(client,method,order="a"):
    data={"partnerCode":m.MERCHANT,"requestId":"test-request","amount":10000,
          "orderId":"AURA-"+order*24,"orderInfo":"Test","redirectUrl":"http://127.0.0.1:5000/payment/gateway/return/1",
          "ipnUrl":m.CALLBACK,"requestType":method,"extraData":""}
    data["signature"]=m.signature({**data,"accessKey":m.ACCESS},m.CREATE_KEYS)
    response=client.post("/api/create",json=data)
    assert response.status_code==200
    return response.json["payUrl"].removeprefix(m.ORIGIN),data

def query(client,data):
    d={"partnerCode":m.MERCHANT,"orderId":data["orderId"],"requestId":"query-1"}
    d["signature"]=m.signature({**d,"accessKey":m.ACCESS},m.QUERY_KEYS)
    return client.post("/api/query",json=d).json

@pytest.mark.parametrize("method,account,code",[
    ("captureWallet","wallet_ok",0),("captureWallet","wallet_low",1001),
    ("payWithATM","atm_ok",0),("payWithATM","atm_low",1001),
    ("payWithCC","cc_ok",0),("payWithCC","cc_low",1001),
    ("payWithATM","atm_locked",1010),("payWithCC","cc_expired",1011)])
def test_outcomes_and_duplicate(client,method,account,code):
    path,data=start(client,method)
    assert query(client,data)["resultCode"]==1000
    assert client.post("/api/create",json=data).json["payUrl"]==m.ORIGIN+path
    form={"account":account,"otp":"000000","action":"pay"}
    headers={"Origin":m.ORIGIN}
    assert client.post(path,data=form,headers=headers).status_code==200
    assert query(client,data)["resultCode"]==1000
    form["otp"]="111111"
    for _ in range(2):
        assert client.post(path,data=form,headers=headers).status_code==200
        assert query(client,data)["resultCode"]==code
    with m.db() as conn:
        balance=conn.execute("SELECT balance FROM accounts WHERE id=?",(account,)).fetchone()[0]
    initial=next(a[3] for a in m.ACCOUNTS if a[0]==account)
    assert balance==initial-(10000 if code==0 else 0)

def test_cancel_expire_invalid_signature(client):
    path,data=start(client,"captureWallet")
    assert client.post("/api/create",json={**data,"signature":"invalid"}).status_code==403
    assert client.post(path,data={"action":"cancel"},headers={"Origin":"http://evil.test"}).status_code==403
    assert client.post(path,data={"action":"cancel"},headers={"Origin":m.ORIGIN}).status_code==200
    assert query(client,data)["resultCode"]==1006
    _,second=start(client,"captureWallet","b")
    with m.db() as conn:
        conn.execute("UPDATE transactions SET expires=0 WHERE order_id=?",(second["orderId"],))
    assert query(client,second)["resultCode"]==1005
