"""Local callback-only HTTP relay for an HTTPS tunnel during sandbox demo.

Bind loopback only. Expose this port, NOT Flask's main port or React.
The main Flask app validates the callback HMAC, amount and transaction ID.
"""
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
    opener=build_opener(ProxyHandler({}),_NoRedirect())
    try:
        try:
            response=opener.open(req,timeout=10)
        except HTTPError as exc:
            response=exc
        with response:
            status=response.code
            data=response.read(32769)
        if not 200<=status<=599 or 300<=status<=399 or len(data)>32768:
            return b"",502
        return data,status
    except OSError:
        return b"",502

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

@relay.after_request
def headers(response):
    response.headers["Cache-Control"]="no-store"
    response.headers["X-Content-Type-Options"]="nosniff"
    return response

if __name__=="__main__":
    from waitress import serve
    print("AURA callback-only relay: http://127.0.0.1:5001 (sandbox)")
    serve(relay,host="127.0.0.1",port=5001,threads=4,max_request_body_size=32768)
