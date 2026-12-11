"""Store operations for customers and management staff."""
from contextlib import closing
import re
import sqlite3

from flask import g, jsonify, request

from database.db import get_db_connection, write_admin_audit
from services.coupons import coupon_code
from services.order_validation import PHONE_RE


def _error(message, status=400):
    return jsonify(success=False, error=message), status


def _body():
    value = request.get_json(silent=True)
    if not isinstance(value, dict):
        raise ValueError('Dữ liệu JSON không hợp lệ.')
    return value


def _text(body, key, minimum, maximum):
    value = body.get(key, '')
    if not isinstance(value, str) or not minimum <= len(value.strip()) <= maximum:
        raise ValueError('Nội dung không hợp lệ: ' + key)
    return value.strip()


def _integer(body, key, minimum, maximum):
    value = body.get(key)
    if type(value) is not int or not minimum <= value <= maximum:
        raise ValueError('Giá trị không hợp lệ: ' + key)
    return value


def register_store_routes(app, require_login, require_admin, require_management, require_csrf, refresh_catalog):
    @app.get('/api/customer/addresses')
    @require_login
    def addresses():
        if g.user['role'] != 'CUSTOMER':
            return _error('Chỉ dành cho Customer.', 403)
        with closing(get_db_connection()) as conn:
            rows = conn.execute("""SELECT id,label,name,phone,address,is_default FROM customer_addresses
                WHERE user_id=? ORDER BY is_default DESC,id""", (g.user['id'],))
            return jsonify(success=True, addresses=[dict(row) for row in rows])

    @app.post('/api/customer/addresses')
    @app.route('/api/customer/addresses/<int:address_id>', methods=['PUT', 'DELETE'])
    @require_login
    @require_csrf
    def save_address(address_id=None):
        if g.user['role'] != 'CUSTOMER':
            return _error('Chỉ dành cho Customer.', 403)
        owner = g.user['id']
        try:
            values = None
            if request.method != 'DELETE':
                body = _body()
                values = tuple(_text(body, key, low, high) for key, low, high in (
                    ('label', 1, 60), ('name', 2, 120), ('phone', 1, 30), ('address', 5, 300)))
                if not PHONE_RE.fullmatch(values[2]):
                    raise ValueError('Số điện thoại Việt Nam không hợp lệ.')
                default = body.get('is_default', False)
                if type(default) is not bool:
                    raise ValueError('Địa chỉ mặc định không hợp lệ.')
            with closing(get_db_connection()) as conn, conn:
                conn.execute('BEGIN IMMEDIATE')
                existing = conn.execute("""SELECT id,is_default FROM customer_addresses
                    WHERE user_id=? ORDER BY id""", (owner,)).fetchall()
                current = next((row for row in existing if row['id'] == address_id), None)
                if address_id is not None and current is None:
                    return _error('Không tìm thấy địa chỉ.', 404)
                if request.method == 'DELETE':
                    conn.execute('DELETE FROM customer_addresses WHERE id=?', (address_id,))
                    if current['is_default']:
                        conn.execute("""UPDATE customer_addresses SET is_default=1
                            WHERE id=(SELECT MIN(id) FROM customer_addresses WHERE user_id=?)""", (owner,))
                    return jsonify(success=True)
                if address_id is None and len(existing) >= 20:
                    return _error('Sổ địa chỉ đã có 20 mục.', 409)
                default = default or not existing or bool(current and current['is_default'])
                if default:
                    conn.execute('UPDATE customer_addresses SET is_default=0 WHERE user_id=?', (owner,))
                if current:
                    conn.execute("""UPDATE customer_addresses SET label=?,name=?,phone=?,address=?,is_default=?
                        WHERE id=?""", (*values, default, address_id))
                else:
                    address_id = conn.execute("""INSERT INTO customer_addresses
                        (label,name,phone,address,is_default,user_id) VALUES (?,?,?,?,?,?)""",
                        (*values, default, owner)).lastrowid
                return jsonify(success=True, id=address_id), (201 if not current else 200)
        except ValueError as exc:
            return _error(str(exc))

    @app.get('/api/admin/coupons')
    @require_admin
    def coupons():
        with closing(get_db_connection()) as conn:
            rows = conn.execute("""SELECT c.*,
                (SELECT COUNT(*) FROM order_coupons oc JOIN orders o ON o.id=oc.order_id
                 WHERE oc.coupon_id=c.id AND o.status NOT IN ('CANCELLED','REFUNDED')) AS used
                FROM coupons c ORDER BY c.id DESC""")
            return jsonify(success=True, coupons=[dict(row) for row in rows])

    @app.post('/api/admin/coupons')
    @app.put('/api/admin/coupons/<int:coupon_id>')
    @require_admin
    @require_csrf
    def save_coupon(coupon_id=None):
        try:
            body = _body()
            code = coupon_code(body.get('code'))
            kind = body.get('kind')
            if kind not in ('PERCENT', 'FIXED') or type(body.get('active')) is not bool:
                raise ValueError('Loại hoặc trạng thái coupon không hợp lệ.')
            value = _integer(body, 'value', 1, 100 if kind == 'PERCENT' else 10**12)
            minimum = _integer(body, 'minimum', 0, 10**12)
            limit = None if body.get('usage_limit') is None else _integer(body, 'usage_limit', 1, 10**6)
            values = (code, kind, value, minimum, limit, body['active'])
            with closing(get_db_connection()) as conn, conn:
                if coupon_id is None:
                    new_id = conn.execute("""INSERT INTO coupons(code,kind,value,minimum,usage_limit,active)
                        VALUES (?,?,?,?,?,?)""", values).lastrowid
                    action = 'CREATE'
                elif conn.execute("""UPDATE coupons SET code=?,kind=?,value=?,minimum=?,usage_limit=?,active=?
                    WHERE id=?""", (*values, coupon_id)).rowcount:
                    new_id, action = coupon_id, 'UPDATE'
                else:
                    return _error('Không tìm thấy coupon.', 404)
                write_admin_audit(g.user['id'], action, 'coupon', new_id, None, code, conn=conn)
            return jsonify(success=True, id=new_id), (201 if coupon_id is None else 200)
        except ValueError as exc:
            return _error(str(exc))
        except sqlite3.IntegrityError:
            return _error('Mã coupon đã tồn tại.', 409)

    @app.get('/api/admin/stock-receipts')
    @require_management
    def receipts():
        with closing(get_db_connection()) as conn:
            rows = conn.execute("""SELECT r.id,r.reference,r.created_at,r.note,u.full_name AS created_by,
                i.sku,i.quantity FROM (
                    SELECT * FROM stock_receipts ORDER BY id DESC LIMIT 100
                ) r JOIN stock_receipt_items i ON i.receipt_id=r.id
                JOIN users u ON u.id=r.created_by ORDER BY r.id DESC,i.sku""")
            grouped = {}
            for row in rows:
                entry = grouped.setdefault(row['id'], {key: row[key] for key in
                    ('id','reference','created_at','note','created_by')})
                entry.setdefault('items', []).append({'sku': row['sku'], 'quantity': row['quantity']})
            return jsonify(success=True, receipts=list(grouped.values()))

    @app.post('/api/admin/stock-receipts')
    @require_management
    @require_csrf
    def receive_stock():
        try:
            body = _body()
            reference = _text(body, 'reference', 1, 60).upper()
            if not re.fullmatch(r'[A-Z0-9_-]+', reference):
                raise ValueError('Số phiếu chỉ dùng chữ Latin, số, gạch ngang hoặc gạch dưới.')
            note = _text(body, 'note', 0, 500)
            items = body.get('items')
            if not isinstance(items, list) or not 1 <= len(items) <= 30:
                raise ValueError('Phiếu nhập cần từ 1 đến 30 dòng.')
            by_sku = {}
            for item in items:
                if not isinstance(item, dict):
                    raise ValueError('Dòng nhập kho không hợp lệ.')
                sku = _text(item, 'sku', 1, 100)
                if sku in by_sku:
                    raise ValueError('Mỗi SKU chỉ được xuất hiện một lần trên phiếu.')
                by_sku[sku] = _integer(item, 'quantity', 1, 100000)
            with closing(get_db_connection()) as conn, conn:
                conn.execute('BEGIN IMMEDIATE')
                receipt = conn.execute("SELECT id,note FROM stock_receipts WHERE reference=?", (reference,)).fetchone()
                if receipt:
                    lines = dict(conn.execute("SELECT sku,quantity FROM stock_receipt_items WHERE receipt_id=?",
                                              (receipt['id'],)).fetchall())
                    if receipt['note'] == note and lines == by_sku:
                        return jsonify(success=True, id=receipt['id'], message='Phiếu này đã được ghi nhận.')
                    return _error('Số phiếu đã được dùng cho nội dung khác.', 409)
                rid = conn.execute("INSERT INTO stock_receipts(reference,created_by,note) VALUES (?,?,?)",
                                   (reference, g.user['id'], note)).lastrowid
                for sku, quantity in by_sku.items():
                    variant = conn.execute("SELECT id FROM product_variants WHERE sku=?", (sku,)).fetchone()
                    if not variant:
                        raise ValueError(f'Không tìm thấy SKU {sku}.')
                    conn.execute("INSERT INTO stock_receipt_items VALUES (?,?,?,?)",
                                 (rid, variant['id'], sku, quantity))
                    conn.execute("UPDATE product_variants SET stock_quantity=stock_quantity+? WHERE id=?",
                                 (quantity, variant['id']))
                write_admin_audit(g.user['id'], 'CREATE', 'stock_receipt', rid, None, reference, conn=conn)
            refresh_catalog('stock receipt')
            return jsonify(success=True, id=rid, message='Đã nhập kho.'), 201
        except ValueError as exc:
            return _error(str(exc))
