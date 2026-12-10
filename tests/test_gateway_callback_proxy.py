from urllib.request import Request

import pytest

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


def test_relay_vnpay_forwards_only_fixed_paths_and_preserves_signed_query(monkeypatch):
    seen = []

    def forward(req, *, allow_return_redirect):
        seen.append((req.full_url, allow_return_redirect, req.headers))
        if allow_return_redirect:
            return b"", 303, proxy.FRONTEND + "/#/order/7"
        return b'{"RspCode":"00"}', 200, None

    monkeypatch.setattr(proxy, "_send", forward)
    client = proxy.relay.test_client()
    query = "vnp_TxnRef=7&vnp_OrderInfo=A+B&vnp_TxnRef=duplicate"
    ipn = "/payment/gateway/ipn/vnpay"
    returned = "/payment/gateway/return/vnpay"
    assert client.get(ipn + "?" + query, headers={"Authorization": "Bearer sample"}).json == {"RspCode": "00"}
    assert client.get(returned + "?" + query).location == proxy.FRONTEND + "/#/order/7"
    assert client.get("/payment/gateway/ipn/evil?" + query).status_code == 404
    assert seen == [
        (proxy.BACKEND + ipn + "?" + query, False, {}),
        (proxy.BACKEND + returned + "?" + query, True, {}),
    ]



@pytest.mark.parametrize(("location", "expected"), [
    (proxy.FRONTEND + "/#/order/7?vnpay_return=1", 303),
    (proxy.FRONTEND + "/#/order/7?vnpay_return=1&redirect=https://other.test", 502),
    ("https://other.test/#/order/7?vnpay_return=1", 502),
])
def test_relay_only_preserves_expected_vnpay_confirmation(monkeypatch, location, expected):
    class Response:
        code = 303
        headers = {"Location": location}

        def __enter__(self):
            return self

        def __exit__(self, *_):
            pass

        def read(self, _size):
            return b""

        def open(self, _req, *, timeout):
            return self

    monkeypatch.setattr(proxy, "build_opener", lambda *_: Response())
    _, status, redirect = proxy._send(Request(proxy.BACKEND), allow_return_redirect=True)
    assert status == expected
    assert redirect == (location if expected == 303 else None)
