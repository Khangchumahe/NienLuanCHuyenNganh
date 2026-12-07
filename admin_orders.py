"""Admin order management for existing AURA FASHION SQLite schema.
Only allow fulfillment transitions; payment finalization remains with payment service.
"""
import sqlite3
from flask import jsonify, request, g
from database.db import get_db_connection, write_admin_audit

STATES = {'PENDING_PAYMENT', 'PAID', 'CANCELLED', 'SHIPPING', 'DELIVERED', 'REFUNDED'}
ALLOWED = {
    'PENDING_PAYMENT': {'CANCELLED'},
    'PAID': {'SHIPPING', 'CANCELLED', 'REFUNDED'},
    'SHIPPING': {'DELIVERED'},
    'DELIVERED': set(),
    'CANCELLED': set(),
    'REFUNDED': set(),
}


def register_admin_order_routes(app, require_management, require_csrf):
    @app.get('/api/admin/orders')
    @require_management
    def admin_list_orders():
        status = request.args.get('status', '').strip().upper()
        if status and status not in STATES:
            return jsonify(success=False, error='Trang thai khong hop le'), 400
        conn = get_db_connection()
        try:
            sql = '''SELECT o.id, o.order_code, o.customer_name, o.customer_phone,
                            o.total_amount, o.status, o.payment_method, o.created_at,
                            (SELECT COUNT(*) FROM order_items oi WHERE oi.order_id=o.id) item_count
                     FROM orders o'''
            args = []
            if status:
                sql += ' WHERE o.status = ?'
                args.append(status)
            paged = 'page' in request.args or 'page_size' in request.args
            if paged:
                page = request.args.get('page', default=1, type=int)
                page_size = request.args.get('page_size', default=20, type=int)
                if page is None or page < 1 or page_size is None or page_size < 1:
                    return jsonify(success=False, error='page và page_size phải là số nguyên dương.'), 400
                page_size = min(page_size, 100)
                count_sql = 'SELECT COUNT(*) FROM orders' + (' WHERE status=?' if status else '')
                total = conn.execute(count_sql, args).fetchone()[0]
                sql += ' ORDER BY o.id DESC LIMIT ? OFFSET ?'
                query_args = [*args, page_size, (page - 1) * page_size]
            else:
                sql += ' ORDER BY o.id DESC LIMIT 100'
                query_args, total = args, None
            orders = [dict(row) for row in conn.execute(sql, query_args)]
            result = {'success': True, 'orders': orders, 'count': len(orders)}
            if paged:
                result['pagination'] = {'page': page, 'page_size': page_size, 'total': total}
            return jsonify(result)
        finally:
            conn.close()

    @app.get('/api/admin/orders/<int:order_id>')
    @require_management
    def admin_order_detail(order_id):
        conn = get_db_connection()
        try:
            order = conn.execute('SELECT * FROM orders WHERE id=?', (order_id,)).fetchone()
            if order is None:
                return jsonify(success=False, error='Khong tim thay don hang'), 404
            items = conn.execute('''
                SELECT oi.id, oi.variant_id, oi.quantity, oi.unit_price, oi.subtotal,
                       pv.sku, pv.color, pv.size, p.name AS product_name
                FROM order_items oi JOIN product_variants pv ON pv.id=oi.variant_id
                JOIN products p ON p.id=pv.product_id
                WHERE oi.order_id=? ORDER BY oi.id
            ''', (order_id,)).fetchall()
            payments = conn.execute('''SELECT id, transaction_code, amount, status, created_at
                                       FROM payments WHERE order_id=? ORDER BY id''', (order_id,)).fetchall()
            history = conn.execute('''SELECT id, old_status, new_status, note, changed_at
                                      FROM order_status_history WHERE order_id=? ORDER BY id DESC''', (order_id,)).fetchall()
            gateway = conn.execute('SELECT provider,state FROM gateway_attempts WHERE order_id=?',(order_id,)).fetchone()
            return jsonify(success=True, order=dict(order), items=[dict(r) for r in items],
                           payments=[dict(r) for r in payments], history=[dict(r) for r in history],
                           **({'gateway':dict(gateway)} if gateway else {}))
        finally:
            conn.close()

    @app.patch('/api/admin/orders/<int:order_id>/status')
    @require_management
    @require_csrf
    def admin_change_order_status(order_id):
        data = request.get_json(silent=True)
        if not isinstance(data, dict) or not isinstance(data.get('status'), str):
            return jsonify(success=False, error='Gửi JSON hợp lệ với trường status.'), 400
        desired = data['status'].strip().upper()
        if desired not in STATES:
            return jsonify(success=False, error='Trạng thái yêu cầu không hợp lệ.'), 400
        conn = get_db_connection()
        try:
            conn.execute('BEGIN IMMEDIATE')
            row = conn.execute('SELECT status FROM orders WHERE id=?', (order_id,)).fetchone()
            if row is None:
                conn.rollback()
                return jsonify(success=False, error='Không tìm thấy đơn hàng.'), 404
            previous = row['status']
            if desired not in ALLOWED.get(previous, set()):
                conn.rollback()
                next_steps = ALLOWED.get(previous, set())
                if previous == 'PENDING_PAYMENT':
                    guidance = 'Đơn chờ thanh toán chỉ có thể hủy khi giao dịch còn PENDING; trạng thái thanh toán do cổng thanh toán cập nhật.'
                elif next_steps:
                    guidance = 'Bước kế tiếp hợp lệ: ' + ', '.join(sorted(next_steps)) + '.'
                else:
                    guidance = 'Đây là trạng thái cuối, không thể chuyển tiếp.'
                return jsonify(success=False, error=(
                    f'Không thể chuyển đơn từ {previous} sang {desired}. {guidance}'
                )), 409
            if desired in ('CANCELLED', 'REFUNDED'):
                if conn.execute('SELECT 1 FROM gateway_attempts WHERE order_id=?', (order_id,)).fetchone():
                    conn.rollback()
                    return jsonify(success=False,error='Đơn sandbox chính thức cần đối soát hoặc hoàn tiền tại nhà cung cấp; chưa hỗ trợ hủy/hoàn tiền tự động.'),409
                if desired == 'REFUNDED' and previous != 'PAID':
                    conn.rollback()
                    return jsonify(success=False, error='Chỉ đơn đã thanh toán mới được hoàn tiền.'), 409
                payments = conn.execute('SELECT status FROM payments WHERE order_id=?', (order_id,)).fetchall()
                expected_payment_status = 'SUCCESS' if previous == 'PAID' else 'PENDING'
                if not payments or any(p['status'] != expected_payment_status for p in payments):
                    conn.rollback()
                    message = ('Trạng thái thanh toán không phù hợp để hoàn tiền.' if previous == 'PAID'
                               else 'Giao dịch không còn chờ xử lý; không thể hủy đơn hoặc hoàn kho an toàn.')
                    return jsonify(success=False, error=message), 409
                items = conn.execute('SELECT variant_id, quantity FROM order_items WHERE order_id=?', (order_id,)).fetchall()
                for item in items:
                    conn.execute('UPDATE product_variants SET stock_quantity = stock_quantity + ? WHERE id=?',
                                 (item['quantity'], item['variant_id']))
                payment_status = 'REFUNDED' if previous == 'PAID' else 'CANCELLED'
                conn.execute("UPDATE payments SET status=? WHERE order_id=? AND status=?",
                             (payment_status, order_id, expected_payment_status))
            updated = conn.execute('UPDATE orders SET status=? WHERE id=? AND status=?',
                                   (desired, order_id, previous))
            if updated.rowcount != 1:
                raise RuntimeError('Trang thai don hang vua thay doi')
            # SQLite trigger trg_track_order_status appends the transition history.
            write_admin_audit(g.user['id'], 'change_status', 'order', order_id,
                              {'status': previous}, {'status': desired}, conn)
            conn.commit()
            if desired in ('CANCELLED', 'REFUNDED'):
                from app import _sync_catalog_in_background
                _sync_catalog_in_background('admin order cancellation stock restoration')
            return jsonify(success=True, order_id=order_id, old_status=previous, status=desired)
        except (sqlite3.Error, RuntimeError):
            conn.rollback()
            app.logger.exception('Failed to update order %s', order_id)
            return jsonify(success=False, error='Không thể cập nhật đơn hàng do lỗi cơ sở dữ liệu.'), 500
        finally:
            conn.close()
