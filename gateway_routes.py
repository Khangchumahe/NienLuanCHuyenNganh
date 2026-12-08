"""Separate official sandbox API; existing local simulator stays available."""
from flask import g, jsonify, redirect, request
from services import official_gateway as gateway

def register_gateway_routes(app,require_login,require_customer_payment):
    def respond(fn):
        try:
            response=jsonify(success=True, **fn())
            response.headers["Cache-Control"]="no-store"
            return response
        except gateway.GatewayError as exc:
            return jsonify(success=False,error=str(exc)),exc.status

    @app.get("/api/payment/gateway/<int:order_id>")
    @require_login
    def gateway_state(order_id):
        if g.user["role"]!="CUSTOMER":
            return jsonify(success=False,error="Chỉ dành cho CUSTOMER."),403
        return respond(lambda:gateway.read_state(order_id,g.user["id"]))

    @app.post("/api/payment/gateway/<int:order_id>/start")
    @require_customer_payment
    def gateway_start(order_id):
        data=request.get_json(silent=True)
        if not isinstance(data,dict) or not isinstance(data.get("provider"),str):
            return jsonify(success=False,error="Chọn nhà cung cấp sandbox."),400
        return respond(lambda:{"gateway":gateway.start(order_id,g.user["id"],data["provider"],data.get("method","captureWallet"))})

    @app.post("/api/payment/gateway/<int:order_id>/reconcile")
    @require_customer_payment
    def gateway_reconcile(order_id):
        return respond(lambda:gateway.reconcile(order_id,g.user["id"]))

    @app.post("/payment/gateway/callback/<provider>")
    def gateway_callback(provider):
        if provider not in gateway.NAMES or (gateway.mock_mode() and provider!="momo"):
            return "",404
        if request.content_length is None or request.content_length>32768:
            return "",400
        try:
            gateway.callback(provider,request.get_json(silent=True))
        except gateway.GatewayError as exc:
            if provider=="zalopay":
                return jsonify(return_code=-1 if exc.status==403 else 0,return_message="Invalid or unconfirmed")
            return "",exc.status
        if provider=="zalopay":
            return jsonify(return_code=1,return_message="success")
        return "",204

    @app.get("/payment/gateway/return/<int:order_id>")
    def gateway_return(order_id):
        cfg=next((c for p in gateway.NAMES if (c:=gateway.configuration(p))),None)
        if not cfg:
            return "Sandbox unavailable",503
        # Never trust return parameters, never change payment state here.
        return redirect(cfg["frontend"]+"/#/order/"+str(order_id),303)
