"""
Flask Application for Clothing Store
Tích hợp: RAG AI Chatbot, Virtual Payment Simulator, SQL Database (Triggers & Stored Procedures)
"""

from threading import Thread
from time import monotonic
import json
import hashlib
import re

from dotenv import load_dotenv
from flask import (
    Flask, Response, abort, render_template, request, jsonify, session, g,
    redirect, url_for,
)
from functools import wraps
import os
import secrets
from werkzeug.exceptions import HTTPException
from werkzeug.middleware.proxy_fix import ProxyFix
from markupsafe import escape

if os.environ.get('APP_ENV', '').lower() not in {'test', 'testing', 'eval', 'evaluation'}:
    load_dotenv()

from database.db import (
    init_db, get_all_products, get_product_by_id, 
    sp_create_order_and_deduct_stock, get_db_stats,
    create_user, verify_user, get_db_connection, start_order_expiry_scheduler
)
init_db()
from services.rag_engine import rag_service
from services.product_catalog_service import CatalogIndexRefreshService, ProductCatalogService
rag_index_refresh_service = CatalogIndexRefreshService(rag_service)
product_catalog_service = ProductCatalogService(rag_index_refresh_service)
rag_index_refresh_service.check_startup_consistency()
from services.payment_service import (
    generate_checksum, verify_checksum, process_mock_payment_callback,
    create_zalopay_order_payload, OFFICIAL_TEST_CARDS, OFFICIAL_WALLETS,
    process_card_or_wallet_payment, verify_zalopay_callback_mac
)


def _sync_catalog_in_background(reason):
    def sync():
        try:
            rag_service.sync_knowledge_base()
        except Exception:
            app.logger.exception('RAG sync failed after %s', reason)
    Thread(target=sync, name='rag-catalog-sync', daemon=True).start()


def _finalize_checkout_response(result, customer_info, cart_items):
    if result.get('success'):
        result['status'] = 'PENDING_PAYMENT'
        if os.environ.get('PAYMENT_MODE') == 'mock':
            return result
        result['checksum'] = generate_checksum(result['transaction_code'], result['total_amount'])
        result['zalopay'] = create_zalopay_order_payload(
            result['order_code'], result['transaction_code'], result['total_amount'],
            customer_info=customer_info, items=cart_items)
    return result

app = Flask(__name__)
from services.chatbot_guardrails import install_log_filter, SecretRedactionFilter
install_log_filter()
for _log_handler in app.logger.handlers:
    if not any(isinstance(item, SecretRedactionFilter) for item in _log_handler.filters):
        _log_handler.addFilter(SecretRedactionFilter())
if os.environ.get('TRUST_PROXY') == '1':
    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)
app.secret_key = os.environ.get('SECRET_KEY') or os.environ.get('FLASK_SECRET_KEY')
if not app.secret_key and os.environ.get('APP_ENV', '').lower() == 'development':
    app.secret_key = secrets.token_hex(32)
if not app.secret_key:
    raise RuntimeError('SECRET_KEY phải được cấu hình trong môi trường.')
app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE=os.environ.get('FLASK_COOKIE_SAMESITE', 'Lax'),
    SESSION_COOKIE_SECURE=os.environ.get('FLASK_COOKIE_SECURE') == '1',
    MAX_CONTENT_LENGTH=1024 * 1024,
)
if app.config['SESSION_COOKIE_SAMESITE'].lower() == 'none':
    app.config['SESSION_COOKIE_SECURE'] = True
_development_origins = ['http://localhost:5173', 'http://127.0.0.1:5173']
_cors_origins = [origin.strip() for origin in os.environ.get('CORS_ORIGINS', '').split(',') if origin.strip()]
if not _cors_origins and os.environ.get('APP_ENV', '').lower() == 'development':
    _cors_origins = _development_origins
try:
    from flask_cors import CORS
    CORS(app, origins=_cors_origins, supports_credentials=True) if _cors_origins else None
except ImportError:
    CORS = None
start_order_expiry_scheduler(
    on_expired=lambda count: _sync_catalog_in_background(f'expiry stock restoration ({count} orders)')
)
from services.rate_limit import rate_limiter
_login_failures = rate_limiter.entries
_login_failures_lock = rate_limiter.lock


def debug_enabled(value=None):
    """Enable Flask debug only for the explicit value FLASK_DEBUG=1."""
    if value is None:
        value = os.environ.get('FLASK_DEBUG')
    return value == '1'


@app.errorhandler(HTTPException)
def handle_http_error(error):
    messages = {
        400: 'Yêu cầu không hợp lệ.', 403: 'Bạn không có quyền thực hiện thao tác này.',
        401: 'Bạn cần đăng nhập.', 404: 'Không tìm thấy nội dung yêu cầu.',
        405: 'Phương thức yêu cầu không được hỗ trợ.', 429: 'Bạn gửi yêu cầu quá nhanh. Vui lòng thử lại sau.',
    }
    message = messages.get(error.code, 'Yêu cầu không thể xử lý.')
    if not request.path.startswith('/api/') and request.accept_mimetypes.best == 'text/html':
        return Response(f'<!doctype html><html lang="vi"><meta charset="utf-8"><title>Lỗi {error.code}</title><h1>{error.code}</h1><p>{escape(message)}</p></html>', status=error.code, mimetype='text/html')
    return jsonify(success=False, error=message, error_code=f'HTTP_{error.code}'), error.code


@app.errorhandler(Exception)
def handle_unexpected_error(error):
    app.logger.exception('Unhandled request error')
    if not request.path.startswith('/api/') and request.accept_mimetypes.best == 'text/html':
        return Response('<!doctype html><html lang="vi"><meta charset="utf-8"><title>Lỗi hệ thống</title><h1>Đã xảy ra lỗi hệ thống.</h1></html>', status=500, mimetype='text/html')
    return jsonify(success=False, error='Đã xảy ra lỗi hệ thống. Vui lòng thử lại sau.', error_code='INTERNAL_ERROR'), 500


@app.after_request
def add_security_headers(response):
    response.headers.setdefault('X-Content-Type-Options', 'nosniff')
    response.headers.setdefault('X-Frame-Options', 'DENY')
    response.headers.setdefault('Referrer-Policy', 'strict-origin-when-cross-origin')
    # Inline scripts/styles are currently present in index, customer, and admin
    # templates. Keep them working, but migrate to nonce/hash CSP before removing
    # unsafe-inline (tracked as a security hardening follow-up).
    response.headers.setdefault(
        'Content-Security-Policy',
        "default-src 'self'; script-src 'self' 'unsafe-inline' https://cdnjs.cloudflare.com; "
        "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com https://cdnjs.cloudflare.com; "
        "font-src 'self' https://fonts.gstatic.com https://cdnjs.cloudflare.com data:; "
        "img-src 'self' data: https://images.unsplash.com https://sandbox.zalopay.com.vn "
        "https://cdn.haitrieu.com; connect-src 'self' https:; frame-ancestors 'none';",
    )
    if request.path.startswith('/api/') and response.is_json:
        body = response.get_json(silent=True)
        if isinstance(body, dict):
            success = bool(body.get('success', response.status_code < 400))
            body['success'] = success
            if success:
                body.setdefault('data', {k: v for k, v in body.items() if k not in ('success', 'data')})
            else:
                if 'error' not in body and isinstance(body.get('message'), str):
                    body['error'] = body['message']
                body.setdefault('error', 'Yêu cầu không thể xử lý.')
                body.setdefault('error_code', f'HTTP_{response.status_code}')
            response.set_data(app.json.dumps(body, ensure_ascii=False))
            response.content_type = 'application/json; charset=utf-8'
    origin = request.headers.get('Origin')
    if origin and origin in _cors_origins and CORS is None:
        response.headers['Access-Control-Allow-Origin'] = origin
        response.headers['Access-Control-Allow-Credentials'] = 'true'
        response.headers['Access-Control-Allow-Headers'] = 'Content-Type, X-CSRF-Token'
        response.headers['Access-Control-Allow-Methods'] = 'GET, POST, PUT, PATCH, DELETE, OPTIONS'
        response.headers.add('Vary', 'Origin')
    return response


def current_user():
    user_id = session.get('user_id')
    if not isinstance(user_id, int):
        return None
    conn = get_db_connection()
    try:
        row = conn.execute(
            'SELECT id, email, full_name, phone, role FROM users '
            'WHERE id = ? AND is_active = 1', (user_id,)
        ).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def require_login(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        g.user = current_user()
        if g.user is None:
            return jsonify(success=False, error='Bạn cần đăng nhập'), 401
        return view(*args, **kwargs)
    return wrapped


def require_admin(view):
    @wraps(view)
    @require_login
    def wrapped(*args, **kwargs):
        if g.user['role'] != 'ADMIN':
            return jsonify(success=False, error='Bạn không có quyền Admin'), 403
        return view(*args, **kwargs)
    return wrapped


def require_management(view):
    @wraps(view)
    @require_login
    def wrapped(*args, **kwargs):
        if g.user['role'] not in ('ADMIN', 'STAFF'):
            return jsonify(
                success=False,
                error='Bạn không có quyền quản lý'
            ), 403
        return view(*args, **kwargs)
    return wrapped


def require_csrf(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        expected = session.get('csrf_token')
        supplied = request.headers.get('X-CSRF-Token', '')
        if not expected or not secrets.compare_digest(expected, supplied):
            return jsonify(success=False, error='CSRF token không hợp lệ'), 403
        return view(*args, **kwargs)
    wrapped.requires_csrf = True
    return wrapped


def require_customer_payment(view):
    @wraps(view)
    @require_login
    @require_csrf
    def wrapped(*args, **kwargs):
        if g.user['role'] != 'CUSTOMER':
            return jsonify(success=False, error='Bạn cần dùng tài khoản khách hàng để thanh toán.'), 403
        return view(*args, **kwargs)
    return wrapped


def require_payment_simulation_enabled(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        enabled = os.environ.get('ALLOW_PAYMENT_SIMULATION') == '1' or (
            os.environ.get('APP_ENV', '').lower() == 'development'
        )
        if not enabled:
            return jsonify(success=False, error='Mô phỏng thanh toán đã bị tắt.'), 403
        return view(*args, **kwargs)
    return wrapped


def account_home(user):
    if user['role'] == 'ADMIN':
        return url_for('admin_dashboard_page')
    if user['role'] == 'STAFF':
        return url_for('staff_orders_page')
    return url_for('customer_page')


@app.get('/login')
def login_page():
    user = current_user()
    if user:
        return redirect(account_home(user))
    return render_template('customer_portal.html')


@app.route('/api/auth/register', methods=['POST'])
def api_register():
    address = request.remote_addr
    retry_after = _register_attempt_retry_after(address)
    if retry_after:
        return jsonify(
            success=False,
            error='Bạn gửi yêu cầu đăng ký quá nhiều lần. Vui lòng thử lại sau.',
        ), 429, {'Retry-After': str(retry_after)}
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        rate_limiter.record(f'register-ip:{address or "unknown"}', 10 * 60)
        return jsonify(success=False, error='Cần gửi JSON hợp lệ'), 400
    result = create_user(data.get('email'), data.get('password'),
                         data.get('full_name'), data.get('phone'))
    if not result.get('success'):
        rate_limiter.record(f'register-ip:{address or "unknown"}', 10 * 60)
    return jsonify(result), (201 if result['success'] else 400)


_LOGIN_FAILURE_LIMIT = 5
_LOGIN_WINDOW_SECONDS = 5 * 60
def _login_rate_now():
    return monotonic()


def _login_rate_keys(address, email):
    address = str(address or 'unknown')[:128]
    normalized_email = email.strip().lower() if isinstance(email, str) else ''
    if len(normalized_email) > 254:
        normalized_email = 'oversize:' + hashlib.sha256(
            normalized_email.encode('utf-8', errors='replace')
        ).hexdigest()
    return (f'login-pair:{address}:{normalized_email}', f'login-ip:{address}')


def _login_retry_after(address, email):
    rate_limiter.clock = _login_rate_now
    pair_key, ip_key = _login_rate_keys(address, email)
    return max(rate_limiter.check(pair_key, 5, _LOGIN_WINDOW_SECONDS),
               rate_limiter.check(ip_key, 100, _LOGIN_WINDOW_SECONDS))


def _record_login_failure(address, email):
    rate_limiter.clock = _login_rate_now
    for key in _login_rate_keys(address, email):
        rate_limiter.record(key, _LOGIN_WINDOW_SECONDS)


def _register_rate_keys(address):
    return (f'register-ip:{str(address or "unknown")[:128]}',)


def _register_attempt_retry_after(address):
    rate_limiter.clock = _login_rate_now
    return rate_limiter.check(_register_rate_keys(address)[0], 20, 10 * 60)


def _clear_login_failures(address, email):
    for key in _login_rate_keys(address, email):
        rate_limiter.clear(key)


@app.route('/api/auth/login', methods=['POST'])
def api_login():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify(success=False, error='Cần gửi JSON hợp lệ'), 400
    raw_email = data.get('email')
    email = raw_email.strip().lower() if isinstance(raw_email, str) else ''
    password = data.get('password')
    address = request.remote_addr
    retry_after = _login_retry_after(address, email)
    if retry_after:
        return jsonify(
            success=False,
            error='Bạn đăng nhập quá nhiều lần. Vui lòng thử lại sau.',
        ), 429, {'Retry-After': str(retry_after)}

    user = None
    if isinstance(password, str) and len(email) <= 254 and len(password) <= 1024:
        user = verify_user(email, password)
    if not user:
        _record_login_failure(address, email)
        return jsonify(success=False, error='Email hoặc mật khẩu không đúng'), 401
    _clear_login_failures(address, email)
    session.clear()
    session['user_id'] = user['id']
    session['csrf_token'] = secrets.token_urlsafe(32)
    session.permanent = False
    return jsonify(success=True, user=user, csrf_token=session['csrf_token'])


@app.route('/api/auth/me', methods=['GET'])
@require_login
def api_me():
    return jsonify(success=True, user=g.user, csrf_token=session.get('csrf_token'))


@app.route('/api/auth/logout', methods=['POST'])
@require_login
@require_csrf
def api_logout():
    session.clear()
    return jsonify(success=True, message='Đã đăng xuất')


@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/products', methods=['GET'])
def api_products():
    category_id = request.args.get('category_id', type=int)
    search = request.args.get('search', type=str)
    products = get_all_products(category_id=category_id, search=search)
    if 'page' in request.args or 'page_size' in request.args:
        page, page_size = request.args.get('page', default=1, type=int), request.args.get('page_size', default=20, type=int)
        if page is None or page < 1 or page_size is None or page_size < 1:
            return jsonify(success=False, error='page và page_size phải là số nguyên dương.'), 400
        page_size = min(page_size, 100)
        total = len(products)
        products = products[(page - 1) * page_size:page * page_size]
        return jsonify(success=True, products=products, pagination={'page': page, 'page_size': page_size, 'total': total})
    return jsonify({'success': True, 'products': products})


@app.get('/api/categories')
def api_categories():
    conn = get_db_connection()
    try:
        rows = conn.execute('SELECT id,name,slug,description FROM categories WHERE is_active=1 ORDER BY id').fetchall()
        return jsonify(success=True, categories=[dict(row) for row in rows])
    finally:
        conn.close()


@app.get('/api/health')
def api_health():
    return jsonify(success=True, status='ok')

@app.route('/api/products/<int:product_id>', methods=['GET'])
def api_product_detail(product_id):
    product = get_product_by_id(product_id)
    if not product:
        return jsonify({'success': False, 'message': 'Không tìm thấy sản phẩm'}), 404
    if not product['is_published']:
        user = current_user()
        if not user or user['role'] not in ('ADMIN', 'STAFF'):
            return jsonify({'success': False, 'message': 'Không tìm thấy sản phẩm'}), 404
    return jsonify({'success': True, 'product': product})


@app.route('/api/orders/checkout', methods=['POST'])
@require_customer_payment
def api_checkout():
    """API dat hang va lien ket voi Customer"""
    data = request.get_json(silent=True)

    from services.order_validation import validate_checkout
    checkout, validation_error = validate_checkout(data, default_name=g.user['full_name'], default_phone=g.user.get('phone'))
    if validation_error:
        return jsonify(success=False, error=validation_error, error_code='INVALID_CHECKOUT'), 400
    customer_info, cart_items, payment_method = checkout['customer'], checkout['items'], checkout['payment_method']

    # Create order, reserve stock, and link the customer in one transaction.
    result = sp_create_order_and_deduct_stock(
        customer_info,
        cart_items,
        payment_method,
        customer_user_id=g.user['id']
    )

    if not result['success']:
        return jsonify(result), (409 if result.get('error_code') in ('OUT_OF_STOCK', 'PENDING_ORDER_LIMIT') else 400)

    # Dong bo RAG sau khi don duoc tao
    _sync_catalog_in_background('checkout stock deduction')

    _finalize_checkout_response(result, customer_info, cart_items)
    return jsonify(result)


@app.route('/api/payment/test-cards', methods=['GET'])
def api_test_cards():
    if os.environ.get('PAYMENT_MODE') == 'mock':
        return jsonify(success=False,error='Sử dụng cổng thanh toán thử nghiệm độc lập.'),410
    """API lấy danh sách thẻ tín dụng mẫu có sẵn chính thức để hiển thị trên giao diện"""
    return jsonify({
        'success': True,
        'cards': OFFICIAL_TEST_CARDS,
        'wallets': OFFICIAL_WALLETS
    })


@app.route('/api/payment/process-card', methods=['POST'])
@require_customer_payment
def api_process_card_payment():
    if os.environ.get('PAYMENT_MODE') == 'mock':
        return jsonify(success=False,error='Sử dụng cổng thanh toán thử nghiệm độc lập.'),410
    """API xác thực và xử lý thanh toán qua thẻ tín dụng/ATM hoặc ví ZaloPay kèm OTP 3D-Secure"""
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify(success=False, error='Cần gửi JSON hợp lệ.'), 400
    transaction_code = data.get('transaction_code')
    payment_type = data.get('payment_type', 'CREDIT_CARD')
    card_data = data.get('card_data')
    wallet_data = data.get('wallet_data')
    otp = data.get('otp', '')

    if not isinstance(transaction_code, str) or not transaction_code.strip():
        return jsonify({'success': False, 'message': 'Thiếu mã giao dịch!'}), 400
    if not isinstance(otp, str) or any(item is not None and not isinstance(item, dict) for item in (card_data, wallet_data)):
        return jsonify(success=False, error='Dữ liệu xác thực thanh toán không hợp lệ.'), 400
    if card_data and not isinstance(card_data.get('card_number', ''), str):
        return jsonify(success=False, error='Số thẻ không hợp lệ.'), 400

    result = process_card_or_wallet_payment(
        transaction_code=transaction_code.strip(),
        payment_type=payment_type,
        card_data=card_data,
        wallet_data=wallet_data,
        otp=otp.strip(),
        customer_user_id=g.user['id'],
    )

    return jsonify(result), _payment_http_status(result)


@app.route('/api/payment/simulate-callback', methods=['POST'])
@require_payment_simulation_enabled
@require_customer_payment
def api_payment_callback():
    if os.environ.get('PAYMENT_MODE') == 'mock':
        return jsonify(success=False,error='Sử dụng cổng thanh toán thử nghiệm độc lập.'),410
    """API Webhook mô phỏng phản hồi từ cổng thanh toán ảo"""
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify(success=False, error='Cần gửi JSON hợp lệ.'), 400
    transaction_code = data.get('transaction_code')
    status = data.get('status', 'SUCCESS') # SUCCESS hoặc CANCELLED

    if not isinstance(transaction_code, str) or not transaction_code.strip():
        return jsonify({'success': False, 'error': 'Thiếu mã giao dịch!'}), 400
    if status not in ('SUCCESS', 'CANCELLED', 'FAILED'):
        return jsonify(success=False, error='Trạng thái thanh toán không hợp lệ.'), 400

    amount = data.get('amount')
    checksum = data.get('checksum')
    if isinstance(amount, bool) or not isinstance(amount, (int, float)) or not isinstance(checksum, str):
        return jsonify(success=False, error='Thiếu chữ ký hoặc số tiền giao dịch.'), 403
    if isinstance(amount, bool) or not isinstance(amount, (int, float)):
        return jsonify(success=False, error='Số tiền giao dịch không hợp lệ.'), 400
    if not verify_checksum(transaction_code.strip(), amount, checksum):
        return jsonify(success=False, error='Chữ ký giao dịch không hợp lệ.'), 403

    result = process_mock_payment_callback(transaction_code.strip(), status, customer_user_id=g.user['id'])
    # Cập nhật lại kho cho RAG
    if result['success'] and status in ('CANCELLED', 'FAILED') and not result.get('duplicate'):
        _sync_catalog_in_background('cancelled payment stock restoration')
    return jsonify(result), _payment_http_status(result)


@app.post('/api/payment/zalopay/webhook')
def api_zalopay_webhook():
    if os.environ.get('PAYMENT_MODE') == 'mock':
        return jsonify(success=False,error='Cổng thanh toán này không còn hoạt động.'),410
    """Accept a simulated server-to-server callback authenticated with Key2."""
    data = request.get_json(silent=True)
    if not isinstance(data, dict) or not isinstance(data.get('data'), str) or not isinstance(data.get('mac'), str):
        return jsonify(success=False, error='Webhook không hợp lệ.'), 400
    if not verify_zalopay_callback_mac(data['data'], data['mac']):
        return jsonify(success=False, error='MAC webhook không hợp lệ.'), 403
    try:
        payload = json.loads(data['data'])
    except (TypeError, ValueError):
        return jsonify(success=False, error='Nội dung webhook không hợp lệ.'), 400
    transaction_code = payload.get('transaction_code') if isinstance(payload, dict) else None
    status = payload.get('status', 'SUCCESS') if isinstance(payload, dict) else None
    if not isinstance(transaction_code, str) or status not in ('SUCCESS', 'CANCELLED', 'FAILED'):
        return jsonify(success=False, error='Thiếu giao dịch hoặc trạng thái không hợp lệ.'), 400
    result = process_mock_payment_callback(transaction_code, status, customer_user_id=None)
    if result.get('success') and status in ('CANCELLED', 'FAILED') and not result.get('duplicate'):
        _sync_catalog_in_background('webhook stock restoration')
    return jsonify(result), _payment_http_status(result)


def _payment_http_status(result):
    code = result.get('error_code')
    if code == 'PAYMENT_NOT_FOUND':
        return 404
    if code in ('PAYMENT_ALREADY_PROCESSED', 'CONFLICTING_STATUS', 'PENDING_ORDER_LIMIT', 'OUT_OF_STOCK'):
        return 409
    if code == 'DATABASE_ERROR':
        return 500
    if code == 'INVALID_STATUS':
        return 400
    if not result.get('success'):
        return 400
    return 200

from services.agentic_rag import AgenticRAGEngine

agentic_ai = AgenticRAGEngine()

def _chat_rate_allowed(address):
    rate_limiter.clock = monotonic
    key = f'chat:{address}'
    with rate_limiter.lock:
        if rate_limiter.check(key, 20, 60):
            return False
        rate_limiter.record(key, 60)
        return True


@app.route('/api/ai/chat', methods=['POST'])
def api_ai_chat():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify(success=False, error='Cần gửi JSON hợp lệ'), 400
    message = data.get('message')
    if not isinstance(message, str) or not message.strip():
        return jsonify(success=False, error='Vui lòng nhập tin nhắn hợp lệ'), 400
    message = message.strip()
    if len(message) > 500:
        return jsonify(success=False, error='Tin nhắn tối đa 500 ký tự'), 400
    user = current_user()
    chat_identity = f'user:{user["id"]}' if user else f'ip:{request.remote_addr}'
    if not _chat_rate_allowed(chat_identity):
        return jsonify(success=False, error='Bạn gửi nhiều tin nhắn quá nhanh. Hãy thử lại sau ít phút.'), 429, {
            'Retry-After': '60',
        }

    history = data.get('conversation_history', [])
    if not isinstance(history, list):
        history = []
    history = [
        {'role': entry['role'], 'content': entry['content'].strip()[:500]}
        for entry in history[-10:]
        if isinstance(entry, dict)
        and entry.get('role') in ('user', 'assistant')
        and isinstance(entry.get('content'), str)
        and entry['content'].strip()
    ]
    recent_ids = data.get('recent_product_ids', [])
    recent_ids = list(dict.fromkeys(
        product_id for product_id in recent_ids[:3]
        if type(product_id) is int and 0 < product_id < 2**63
    )) if isinstance(recent_ids, list) else []
    product_id = data.get('product_id')
    if type(product_id) is not int or not 0 < product_id < 2**63:
        product_id = None
    customer_user_id = user['id'] if user and user['role'] == 'CUSTOMER' else None
    # An explicit new conversation clears only stylist preferences, not auth.
    if data.get('reset_context') is True:
        session.pop('aura_stylist_profile', None)
        history = []
        recent_ids = []
    profile = session.get('aura_stylist_profile', {})
    if not isinstance(profile, dict):
        profile = {}
    supplied_profile = data.get('customer_profile')
    if isinstance(supplied_profile, dict):
        profile.update({
            key: value for key, value in supplied_profile.items()
            if key in {'gender', 'height_cm', 'weight_kg', 'product_type', 'occasion',
                       'style', 'size', 'color', 'max_price', 'material'}
        })
    from services.agentic_rag import _merge_customer_profile
    profile = _merge_customer_profile(message, profile)
    session['aura_stylist_profile'] = profile

    def result():
        try:
            from services.chatbot_guardrails import (
                catalog_cache_version, get_cached, put_cached, reserve_request, record_outcome,
            )
            identity_type, identity = ('user', str(user['id'])) if user else ('ip_hash', request.remote_addr or 'unknown')
            enabled = os.environ.get('CHATBOT_ENABLED', '1').strip().lower() not in ('0', 'false', 'no', 'off')
            requested_mode = os.environ.get('CHATBOT_MODE', 'auto').strip().lower()
            if requested_mode not in ('auto', 'rules', 'llm'):
                requested_mode = 'auto'
            llm_available = bool(getattr(agentic_ai, 'client', None))
            if not enabled:
                record_outcome(identity_type, identity, 'degraded')
                return {'success': True, 'data': {
                    'answer': 'Chatbot đang tạm tắt. Vui lòng liên hệ AURA để được hỗ trợ.',
                    'recommended_products': [], 'degraded': True, 'mode': 'disabled',
                }}
            effective_mode = 'rules' if requested_mode == 'rules' or not llm_available else 'llm'
            if requested_mode == 'llm' and not llm_available:
                effective_mode = 'rules'
            cacheable = not history and not recent_ids and not product_id and not any(profile.get(key) not in (None, '', 0) for key in ('height_cm', 'weight_kg')) and not re.search(
                r'(?i)\b(?:ORD-[A-Z0-9-]+|đơn hàng|mã đơn|email|\+?84|0\d{8,})\b', message
            )
            cache_version = catalog_cache_version() if cacheable else None
            if effective_mode == 'llm' and cacheable:
                cached = get_cached(message, cache_version)
                if cached is not None:
                    record_outcome(identity_type, identity, 'cache')
                    return {'success': True, 'data': {**cached, 'mode': 'llm', 'cache_hit': True}}
            quota_ok = True
            if effective_mode == 'llm':
                quota_ok = reserve_request(identity_type, identity,
                                           input_tokens=max(1, (len(message) + sum(len(e['content']) for e in history)) // 4),
                                           output_tokens=256)
            if not quota_ok:
                effective_mode = 'rules'
            if effective_mode == 'llm':
                from services.agentic_rag import set_retry_budget_callback, reset_retry_budget_callback
                retry_input_estimate = max(1, (len(message) + sum(len(e['content']) for e in history)) // 4)
                retry_token = set_retry_budget_callback(lambda: reserve_request(
                    identity_type, identity, input_tokens=retry_input_estimate,
                    output_tokens=128, call_count=1,
                ))
                try:
                    chat_data = agentic_ai.chat_with_agent(
                        message, history, customer_user_id, recent_ids, product_id, profile,
                    )
                finally:
                    reset_retry_budget_callback(retry_token)
            else:
                chat_data = agentic_ai._chat_with_local(
                    message, history, customer_user_id, recent_ids, product_id,
                )
            degraded = effective_mode == 'rules' or chat_data.get('rag_trace', {}).get('generation_mode') != 'gemini_generated'
            chat_data['degraded'] = degraded
            chat_data['mode'] = 'rules' if degraded else 'llm'
            chat_data['cache_hit'] = False
            if effective_mode == 'rules' and requested_mode != 'rules':
                chat_data['answer'] = ('Chatbot đang ở chế độ cơ bản theo dữ liệu cửa hàng. ' + chat_data.get('answer', ''))
            from services.chatbot_guardrails import redact_unowned_order_codes
            chat_data['answer'] = redact_unowned_order_codes(chat_data.get('answer', ''), customer_user_id)
            if not degraded and cacheable:
                put_cached(message, cache_version, {k: v for k, v in chat_data.items() if k != 'cache_hit'})
            trace_status=chat_data.get('rag_trace',{}).get('gemini',{}).get('status')
            outcome='circuit_open' if trace_status=='circuit_open' else 'error' if trace_status=='error' else 'degraded' if degraded else 'llm'
            record_outcome(identity_type, identity, outcome)
            return {'success': True, 'data': chat_data}
        except Exception:
            app.logger.error('Chat processing failed (%s)', type(__import__('sys').exc_info()[1]).__name__)
            try:
                from services.chatbot_guardrails import record_outcome
                identity_type, identity = ('user', str(user['id'])) if user else ('ip_hash', request.remote_addr or 'unknown')
                record_outcome(identity_type, identity, 'error')
            except Exception:
                pass
            return {
                'success': False,
                'error': 'Xin lỗi, hiện chưa thể kết nối Gemini hoặc dữ liệu cửa hàng. Bạn thử lại sau nhé.',
            }

    if any(mime == 'application/x-ndjson' and quality > 0 for mime, quality in request.accept_mimetypes):
        def events():
            yield '{"event":"retrieving"}\n'
            yield json.dumps({'event': 'answer', **result()}, ensure_ascii=False) + '\n'

        return Response(events(), mimetype='application/x-ndjson', headers={
            'Cache-Control': 'no-store',
            'X-Accel-Buffering': 'no',
        })
    payload = result()
    return jsonify(payload), 200 if payload['success'] else 503

@app.route('/api/admin/rag/reindex', methods=['POST'])
@app.route('/api/ai/sync-rag', methods=['POST'])
@require_admin
@require_csrf
def api_sync_rag():
    """Đồng bộ lại Knowledge Base của RAG từ SQL"""
    count = rag_index_refresh_service.reindex_all()
    return jsonify({'success': True, 'synced_count': count, 'message': f'Đã đồng bộ {count} tài liệu sản phẩm vào RAG!'})

@app.route('/api/admin/stats', methods=['GET'])
@require_admin
def api_admin_stats():
    """Lấy dữ liệu thống kê kiểm tra Trigger và Database"""
    stats = get_db_stats()
    return jsonify({'success': True, 'stats': stats})


@app.route('/api/admin/llm-usage', methods=['GET'])
@require_admin
def api_admin_llm_usage():
    conn = get_db_connection()
    try:
        rows = conn.execute('''SELECT usage_date, SUM(calls) AS calls,
            SUM(input_tokens_est) AS input_tokens_est, SUM(output_tokens_est) AS output_tokens_est,
            SUM(logical_requests) AS logical_requests, SUM(llm_requests) AS llm_requests,
            SUM(rules_responses) AS rules_responses, SUM(degraded_responses) AS degraded_responses,
            SUM(cache_hits) AS cache_hits, SUM(errors) AS errors, SUM(circuit_open_count) AS circuit_open_count
            FROM llm_usage GROUP BY usage_date ORDER BY usage_date DESC LIMIT 90''').fetchall()
        days=[dict(row) for row in rows]
        for row in days:
            row['degraded_rate']=row['degraded_responses']/row['logical_requests'] if row['logical_requests'] else 0
        return jsonify(success=True, days=days)
    finally:
        conn.close()


# Admin - Quan ly san pham va kho hang
from admin_products import register_admin_product_routes

register_admin_product_routes(
    app,
    require_management,
    require_admin,
    require_csrf,
    product_catalog_service
)
# Admin - Quan ly size, mau sac
from admin_variants import register_admin_variant_routes

register_admin_variant_routes(
    app,
    require_management,
    require_admin,
    require_csrf
)


# Admin - Quan ly don hang
from admin_orders import register_admin_order_routes

register_admin_order_routes(
    app,
    require_management,
    require_csrf
)


# Admin Dashboard
from admin_dashboard import register_admin_dashboard_routes

register_admin_dashboard_routes(
    app,
    require_admin, current_user)


# Customer Portal
from customer_portal import register_customer_routes

register_customer_routes(
    app,
    require_login,
    require_csrf
)




from gateway_routes import register_gateway_routes
register_gateway_routes(app, require_login, require_customer_payment)

from product_social import register_product_social
register_product_social(app, require_login, require_csrf, current_user)


if __name__ == '__main__':
    app.logger.info("Đang khởi chạy AURA Fashion tại http://127.0.0.1:5000")
    app.run(host='127.0.0.1', port=5000, debug=debug_enabled())
