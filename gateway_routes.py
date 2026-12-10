"""Separate official sandbox API; existing local simulator stays available."""
from flask import g, jsonify, redirect, request
from sqlite3 import Error as SQLiteError
from services import official_gateway as gateway, vnpay

def register_gateway_routes(app, require_login, require_customer_payment, refresh_catalog):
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
        def start():
            retry_ref = data.get("retry_ref")
            attempt = gateway.start(order_id, g.user["id"], data["provider"],
                                    client_ip=request.remote_addr, retry_ref=retry_ref)
            if retry_ref and attempt["state"] == "OPEN":
                refresh_catalog("VNPay retry stock reservation")
            return {"gateway": attempt}
        return respond(start)

    @app.post("/api/payment/gateway/<int:order_id>/reconcile")
    @require_customer_payment
    def gateway_reconcile(order_id):
        def reconcile():
            result = gateway.reconcile(order_id, g.user["id"])
            if result.pop("stock_restored", False):
                refresh_catalog("VNPay stock restoration")
            return result
        return respond(reconcile)

    @app.post("/payment/gateway/callback/<provider>")
    def gateway_callback(provider):
        if provider not in ("momo", "zalopay"):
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

    def vnpay_args():
        if len(request.query_string) > 8192:
            raise gateway.GatewayError("Tham số VNPay không hợp lệ.", 400)
        params = {}
        for key, values in request.args.lists():
            if key.startswith("vnp_"):
                if len(values) != 1:
                    raise gateway.GatewayError("Tham số VNPay bị trùng.", 400)
                params[key] = values[0]
        return params

    @app.get(vnpay.IPN_PATH)
    def vnpay_ipn():
        if request.method != "GET":
            return "", 405, {"Allow": "GET"}
        acknowledgements = {
            "00": "Confirm Success", "01": "Order not found",
            "02": "Order already confirmed", "04": "Invalid amount",
            "97": "Invalid signature", "99": "Unconfirmed transaction",
        }
        try:
            state, changed = gateway.vnpay_callback(vnpay_args(), settle=True)
            if state == "FAILED" and changed:
                refresh_catalog("VNPay IPN stock restoration")
            code = "99" if state == "UNKNOWN" else ("00" if changed else "02")
        except gateway.GatewayError as exc:
            code = {403: "97", 404: "01", 422: "04"}.get(exc.status, "99")
        except SQLiteError:
            app.logger.exception("VNPay IPN database error")
            code = "99"
        return jsonify(RspCode=code, Message=acknowledgements[code]), 200, {"Cache-Control": "no-store"}

    @app.get(vnpay.RETURN_PATH)
    def vnpay_return():
        if request.method != "GET":
            return "", 405, {"Allow": "GET"}
        try:
            location = gateway.vnpay_callback(vnpay_args(), settle=False)
        except gateway.GatewayError as exc:
            return exc.args[0], exc.status, {"Cache-Control": "no-store"}
        response = redirect(location, 303)
        response.headers["Cache-Control"] = "no-store"
        return response

    @app.get("/payment/gateway/return/<int:order_id>")
    def gateway_return(order_id):
        cfg=next((c for p in ("momo", "zalopay") if (c:=gateway.configuration(p))),None)
        if not cfg:
            return "Sandbox unavailable",503
        # Never trust return parameters, never change payment state here.
        return redirect(cfg["frontend"]+"/#/order/"+str(order_id),303)
