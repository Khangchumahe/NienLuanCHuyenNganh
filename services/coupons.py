"""Coupon rules shared by management and checkout."""
import re


def coupon_code(value):
    if not isinstance(value, str) or not re.fullmatch(r'[A-Za-z0-9_-]{3,32}', value.strip()):
        raise ValueError('Mã coupon cần 3–32 ký tự gồm chữ Latin, số, gạch ngang hoặc gạch dưới.')
    return value.strip().upper()


def discount_for(conn, code, subtotal):
    coupon = conn.execute("SELECT * FROM coupons WHERE code = ? AND active = 1", (code,)).fetchone()
    if not coupon:
        raise ValueError('Coupon không tồn tại hoặc đã tắt.')
    if subtotal < coupon['minimum']:
        raise ValueError('Giỏ hàng chưa đạt giá trị tối thiểu của coupon.')
    if coupon['usage_limit'] is not None:
        used = conn.execute("""SELECT COUNT(*) FROM order_coupons c JOIN orders o ON o.id = c.order_id
            WHERE c.coupon_id = ? AND o.status NOT IN ('CANCELLED','REFUNDED')""", (coupon['id'],)).fetchone()[0]
        if used >= coupon['usage_limit']:
            raise ValueError('Coupon đã hết lượt sử dụng.')
    discount = subtotal * coupon['value'] // 100 if coupon['kind'] == 'PERCENT' else coupon['value']
    # The current payment flow requires a positive payable amount.
    discount = min(discount, subtotal - 1)
    if discount <= 0:
        raise ValueError('Coupon không áp dụng được cho giá trị đơn này.')
    return coupon['id'], discount
