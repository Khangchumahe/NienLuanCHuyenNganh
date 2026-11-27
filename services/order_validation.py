"""Shared validation for checkout routes."""
import re

PAYMENT_METHODS = {'ZALOPAY_SANDBOX', 'MOMO_SANDBOX', 'VIRTUAL_SANDBOX', 'COD'}
PHONE_RE = re.compile(r'^(?:\+?84|0)(?:3|5|7|8|9)\d{8}$')


def validate_checkout(data, default_name=None, default_phone=None):
    if not isinstance(data, dict):
        return None, 'Dữ liệu đơn hàng không hợp lệ.'
    customer = data.get('customer') if isinstance(data.get('customer'), dict) else {}
    name = str(customer.get('name') or data.get('name') or default_name or '').strip()
    phone = str(customer.get('phone') or data.get('phone') or default_phone or '').strip()
    address = str(customer.get('address', data.get('address', ''))).strip()
    method = str(data.get('payment_method', 'ZALOPAY_SANDBOX')).strip().upper()
    items = data.get('items')
    if not 2 <= len(name) <= 120:
        return None, 'Họ tên phải từ 2 đến 120 ký tự.'
    if not PHONE_RE.fullmatch(phone):
        return None, 'Số điện thoại Việt Nam không hợp lệ.'
    if not 5 <= len(address) <= 300:
        return None, 'Địa chỉ phải từ 5 đến 300 ký tự.'
    if method not in PAYMENT_METHODS:
        return None, 'Phương thức thanh toán không hợp lệ.'
    if not isinstance(items, list) or not 1 <= len(items) <= 30:
        return None, 'Giỏ hàng phải có từ 1 đến 30 dòng.'
    quantities = {}
    for item in items:
        if not isinstance(item, dict) or type(item.get('variant_id')) is not int or type(item.get('quantity')) is not int:
            return None, 'Mỗi sản phẩm cần variant_id và quantity là số nguyên.'
        variant_id, quantity = item['variant_id'], item['quantity']
        if variant_id < 1 or not 1 <= quantity <= 20:
            return None, 'ID biến thể hoặc số lượng không hợp lệ.'
        quantities[variant_id] = quantities.get(variant_id, 0) + quantity
        if quantities[variant_id] > 20:
            return None, 'Tổng số lượng mỗi biến thể không được vượt quá 20.'
    normalized = {'name': name, 'phone': phone, 'address': address}
    return {'customer': normalized,
            'items': [{'variant_id': vid, 'quantity': qty} for vid, qty in quantities.items()],
            'payment_method': method}, None
