from scripts import run_gateway_callback_proxy as proxy

def test_relay_only_exposes_callback_and_return(monkeypatch):
    seen=[]
    monkeypatch.setattr(proxy,"_forward",lambda provider,body:(seen.append((provider,body)) or (b'{"return_code":1}',200)))
    client=proxy.relay.test_client()
    for path in ("/","/api/admin/orders","/api/auth/me","/api/products"):
        assert client.get(path).status_code==404
    assert client.post("/payment/gateway/callback/evil",json={}).status_code==404
    assert client.post("/payment/gateway/callback/momo",data="{}").status_code==415
    r=client.post("/payment/gateway/callback/zalopay",data=b'{"data":"test"}',content_type="application/json")
    assert r.status_code==200 and seen==[("zalopay",b'{"data":"test"}')]
    assert r.headers["Cache-Control"]=="no-store"
    r=client.get("/payment/gateway/return/7?resultCode=0&redirect=https://evil.test")
    assert r.status_code==303 and r.headers["Location"]=="http://127.0.0.1:5173/#/order/7"
