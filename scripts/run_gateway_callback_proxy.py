"""Local callback-only HTTP relay for an HTTPS tunnel during sandbox demo.

Bind loopback only. Expose this port, NOT Flask's main port or React.
The main Flask app validates the callback HMAC, amount and transaction ID.
"""
import re
from urllib.error import HTTPError
from urllib.request import Request, build_opener, ProxyHandler, HTTPRedirectHandler

from flask import Flask, request, Response, redirect

relay = Flask(__name__, static_folder=None)
relay.config["MAX_CONTENT_LENGTH"] = 32768
BACKEND = "http://127.0.0.1:5000"
FRONTEND = "http://127.0.0.1:5173"

class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None

def _forward(provider, body):
    # Fixed destinations; no cookies, authentication headers, arbitrary URL
    # parameters, or incoming forwarding headers are passed through.
    req = Request(BACKEND+"/payment/gateway/callback/"+provider, data=body,
                  headers={"Content-Type":"application/json"}, method="POST")
    data, status, _ = _send(req)
    return data, status


def _send(req, *, allow_return_redirect=False):
    opener=build_opener(ProxyHandler({}),_NoRedirect())
    try:
        try:
            response=opener.open(req,timeout=10)
        except HTTPError as exc:
            response=exc
        with response:
            status=response.code
            data=response.read(32769)
            location = response.headers.get("Location")
        if allow_return_redirect and status == 303 and location:
            if re.fullmatch(re.escape(FRONTEND) + r"/#/order/[1-9][0-9]*(?:\?vnpay_return=1)?", location):
                return b"", 303, location
        if not 200<=status<=599 or 300<=status<=399 or len(data)>32768:
            return b"", 502, None
        return data, status, None
    except (OSError, ValueError):
        return b"", 502, None

@relay.post("/payment/gateway/callback/<provider>")
def callback(provider):
    if provider not in ("momo","zalopay"):
        return "",404
    if request.mimetype!="application/json":
        return "",415
    data,status=_forward(provider,request.get_data(cache=False))
    return Response(data,status=status,content_type="application/json" if provider=="zalopay" else "text/plain")

@relay.get("/payment/gateway/return/<int:order_id>")
def return_to_store(order_id):
    # Ignore every provider/browser query parameter, including status.
    return redirect(FRONTEND+"/#/order/"+str(order_id),303)

def _vnpay_request(path, *, is_return=False):
    query = request.query_string
    if len(query) > 8192 or not re.fullmatch(rb"[!-~]*", query) or b"#" in query:
        return "", 400
    # Forward only to the fixed loopback endpoint and preserve duplicate query
    # fields so that Flask can reject them during callback validation.
    req = Request(BACKEND + path + "?" + query.decode("ascii"), method="GET")
    data, status, location = _send(req, allow_return_redirect=is_return)
    if location:
        return redirect(location, 303)
    return Response(data, status=status, content_type="text/plain" if is_return else "application/json")


@relay.get("/payment/gateway/ipn/vnpay")
def vnpay_ipn():
    return _vnpay_request("/payment/gateway/ipn/vnpay")


@relay.get("/payment/gateway/return/vnpay")
def vnpay_return():
    return _vnpay_request("/payment/gateway/return/vnpay", is_return=True)


@relay.after_request
def headers(response):
    response.headers["Cache-Control"]="no-store"
    response.headers["X-Content-Type-Options"]="nosniff"
    return response

if __name__=="__main__":
    from waitress import serve
    print("AURA callback-only relay: http://127.0.0.1:5001 (sandbox)")
    serve(relay,host="127.0.0.1",port=5001,threads=4,max_request_body_size=32768)
