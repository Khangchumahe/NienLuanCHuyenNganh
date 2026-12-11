"""AURA customer portal: customer-owned orders and profile, without changing admin endpoints."""
from contextlib import closing
import re
import sqlite3
from services.coupons import coupon_code
from flask import render_template, jsonify, request, g
from database.db import get_db_connection, sp_create_order_and_deduct_stock, sp_process_payment_webhook
from services import official_gateway as gateway


def register_customer_routes(app, require_login, require_csrf):
    @app.get('/customer')
    def customer_page():
        return render_template('customer_portal.html')

    @app.get('/api/customer/orders')
    @require_login
    def customer_orders():
        if g.user['role'] != 'CUSTOMER':
            return jsonify(success=False, error='Chỉ dành cho Customer'), 403
        c = get_db_connection()
        try:
            rows = c.execute('''SELECT o.id, o.order_code, o.total_amount, o.status, o.created_at
                FROM orders o JOIN customer_order_links l ON l.order_id=o.id
                WHERE l.user_id=? ORDER BY o.id DESC''', (g.user['id'],)).fetchall()
            return jsonify(success=True, orders=[dict(x) for x in rows])
        finally:
            c.close()

    @app.get('/api/customer/orders/<int:order_id>')
    @require_login
    def customer_order_detail(order_id):
        if g.user['role'] != 'CUSTOMER':
            return jsonify(success=False, error='Chỉ dành cho Customer'), 403
        c = get_db_connection()
        try:
            c.execute('BEGIN')  # consistent order/payment snapshot
            order = c.execute('''SELECT o.* FROM orders o JOIN customer_order_links l ON l.order_id=o.id
                WHERE o.id=? AND l.user_id=?''', (order_id, g.user['id'])).fetchone()
            if not order:
                return jsonify(success=False, error='Không tìm thấy đơn hàng'), 404
            items = c.execute('''SELECT oi.variant_id, oi.quantity, oi.unit_price, oi.subtotal,
                pv.sku, pv.size, pv.color, p.name FROM order_items oi
                JOIN product_variants pv ON pv.id=oi.variant_id
                JOIN products p ON p.id=pv.product_id WHERE oi.order_id=?''', (order_id,)).fetchall()
            history = c.execute('''SELECT old_status, new_status, changed_at FROM order_status_history
                WHERE order_id=? ORDER BY id''', (order_id,)).fetchall()
            # The preceding owner check is authoritative. Expose only the
            # minimal pending transaction reference needed to resume payment.
            payment = None
            if order['status'] == 'PENDING_PAYMENT':
                row = c.execute("""SELECT transaction_code, status, amount
                    FROM payments WHERE order_id=? AND status='PENDING'
                    ORDER BY id LIMIT 1""", (order_id,)).fetchone()
                if row and row['amount'] == order['total_amount']:
                    payment = dict(row)
            gateway = c.execute('SELECT provider,state FROM gateway_attempts WHERE order_id=?', (order_id,)).fetchone()
            order_data = dict(order)
            coupon = c.execute("SELECT code,discount FROM order_coupons WHERE order_id=?", (order_id,)).fetchone()
            if coupon:
                order_data.update(coupon_code=coupon['code'], discount=coupon['discount'])
            return jsonify(success=True, order=order_data, items=[dict(x) for x in items],
                           history=[dict(x) for x in history], payment=payment,
                           **({'gateway':dict(gateway)} if gateway else {}))
        finally:
            c.close()

    @app.post('/api/customer/orders/<int:order_id>/cancel')
    @require_login
    @require_csrf
    def customer_cancel_order(order_id):
        if g.user['role'] != 'CUSTOMER':
            return jsonify(success=False, error='Chỉ dành cho Customer'), 403
        customer_id = g.user['id']
        with closing(get_db_connection()) as conn:
            payment = conn.execute("""SELECT p.transaction_code, o.status, a.provider, a.state AS gateway_state
                FROM payments p JOIN orders o ON o.id=p.order_id
                JOIN customer_order_links l ON l.order_id=o.id
                LEFT JOIN gateway_attempts a ON a.order_id=o.id
                WHERE o.id=? AND l.user_id=? ORDER BY p.id LIMIT 1""",
                (order_id, customer_id)).fetchone()
        if not payment:
            return jsonify(success=False, error='Không tìm thấy đơn hàng'), 404

        from app import _sync_catalog_in_background
        if payment['provider'] == 'vnpay':
            if payment['status'] == 'CANCELLED' and payment['gateway_state'] == 'FAILED':
                return jsonify(success=True, order_id=order_id, new_status='CANCELLED', duplicate=True)
            if payment['status'] != 'PENDING_PAYMENT':
                return jsonify(success=False, error='Chỉ có thể hủy đơn đang chờ thanh toán.'), 409
            try:
                result = gateway.reconcile(order_id, customer_id)
            except gateway.GatewayError as exc:
                return jsonify(success=False, error=str(exc)), exc.status
            if result.get('verified'):
                return jsonify(success=False, error='Đơn đã thanh toán thành công qua VNPay nên không thể hủy từ trang này.'), 409
            if not result.get('failed'):
                return jsonify(success=False, error='VNPay chưa xác nhận giao dịch thất bại hoặc đã hủy. Đơn vẫn chờ thanh toán. Hãy thử hủy lại sau.'), 409
            if result.get('stock_restored'):
                _sync_catalog_in_background('VNPay cancellation stock restoration')
            return jsonify(success=True, order_id=order_id, new_status='CANCELLED')

        if payment['status'] != 'PENDING_PAYMENT':
            return jsonify(success=False, error='Chỉ có thể hủy đơn đang chờ thanh toán.'), 409
        result = sp_process_payment_webhook(payment['transaction_code'], 'CANCELLED', customer_user_id=customer_id)
        if result.get('success') and not result.get('duplicate'):
            _sync_catalog_in_background('customer order cancellation stock restoration')
        return jsonify(result), (200 if result.get('success') else 409)

    @app.patch('/api/customer/profile')
    @require_login
    @require_csrf
    def customer_update_profile():
        if g.user['role'] != 'CUSTOMER':
            return jsonify(success=False, error='Chỉ dành cho Customer'), 403
        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            return jsonify(success=False, error='JSON không hợp lệ'), 400
        name = (data.get('full_name') or '').strip()
        phone = (data.get('phone') or '').strip()
        if not 1 <= len(name) <= 120 or len(phone) > 30:
            return jsonify(success=False, error='Họ tên hoặc số điện thoại không hợp lệ'), 400
        c = get_db_connection()
        try:
            c.execute('UPDATE users SET full_name=?, phone=? WHERE id=? AND role=?', (name, phone, g.user['id'], 'CUSTOMER'))
            c.commit()
            return jsonify(success=True)
        finally:
            c.close()

    @app.post('/api/customer/checkout')
    @require_login
    @require_csrf
    def customer_checkout():
        if g.user['role'] != 'CUSTOMER':
            return jsonify(success=False, error='Chỉ dành cho Customer'), 403
        data = request.get_json(silent=True)
        from services.order_validation import validate_checkout
        normalized_data = dict(data) if isinstance(data, dict) else data
        if isinstance(normalized_data, dict):
            normalized_data.setdefault('name', g.user['full_name'])
            normalized_data.setdefault('phone', g.user.get('phone'))
            normalized_data.setdefault('payment_method', 'VIRTUAL_SANDBOX')
        checkout, validation_error = validate_checkout(normalized_data)
        if validation_error:
            return jsonify(success=False, error=validation_error, error_code='INVALID_CHECKOUT'), 400
        key = request.headers.get('Idempotency-Key')
        if key is not None and not re.fullmatch(r'[A-Za-z0-9_-]{16,80}', key):
            return jsonify(success=False, error='Mã yêu cầu đặt hàng không hợp lệ.'), 400
        try:
            raw_coupon = normalized_data.get('coupon_code', '')
            coupon = coupon_code(raw_coupon) if raw_coupon != '' else None
        except ValueError as exc:
            return jsonify(success=False, error=str(exc), error_code='INVALID_COUPON'), 400
        result = sp_create_order_and_deduct_stock(
            checkout['customer'], checkout['items'], checkout['payment_method'],
            customer_user_id=g.user['id'], coupon=coupon, request_key=key,
        )
        if not result['success']:
            return jsonify(result), (409 if result.get('error_code') in ('OUT_OF_STOCK', 'PENDING_ORDER_LIMIT', 'CHECKOUT_KEY_CONFLICT') else 400)
        if result.get('duplicate'):
            return jsonify(result), 200
        from app import _finalize_checkout_response, _sync_catalog_in_background
        _finalize_checkout_response(result, checkout['customer'], checkout['items'])
        _sync_catalog_in_background('customer checkout stock deduction')
        return jsonify(result), 201
