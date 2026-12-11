"""
Database Manager for Clothing Store
Hỗ trợ: CRUD, Trigger, Indexes, Stored Procedure (Transaction ACID)
"""
import sqlite3
import os
import json
import logging
import uuid
from datetime import datetime, timedelta, timezone
import hashlib
import hmac
import secrets
import threading
import importlib.util
from services.coupons import discount_for
from services.rag_rules import fold, has_fabric, normalize_size

DB_PATH = os.environ.get('AURA_DB_PATH') or os.path.join(os.path.dirname(__file__), 'store.db')
SCHEMA_PATH = os.path.join(os.path.dirname(__file__), 'schema.sql')
logger = logging.getLogger(__name__)
_SCHEMA_LOCK = threading.RLock()
_SCHEMA_READY_PATHS = set()


def ensure_schema():
    """Apply the idempotent schema once per database path before any query."""
    if os.environ.get('APP_ENV', '').lower() in {'test', 'testing', 'eval', 'evaluation'}:
        explicit = os.environ.get('AURA_DB_PATH')
        real_path = os.path.abspath(os.path.join(os.path.dirname(__file__), 'store.db'))
        if not explicit or os.path.abspath(explicit) == real_path:
            raise RuntimeError('Từ chối truy cập DB: chế độ test/eval cần AURA_DB_PATH trỏ tới DB tạm tường minh.')
    path = os.path.abspath(DB_PATH)
    with _SCHEMA_LOCK:
        if path in _SCHEMA_READY_PATHS and os.path.exists(path):
            return
        os.makedirs(os.path.dirname(path), exist_ok=True)
        db_preexisted = os.path.exists(path) and os.path.getsize(path) > 0
        conn = sqlite3.connect(path, timeout=30)
        conn.row_factory = sqlite3.Row
        try:
            conn.execute("PRAGMA busy_timeout = 30000")
            _preflight_legacy_data(conn)
            if db_preexisted and _has_pending_migrations(conn):
                _backup_database(conn, path)
            conn.execute("PRAGMA journal_mode = WAL")
            with open(SCHEMA_PATH, 'r', encoding='utf-8') as schema_file:
                conn.executescript(schema_file.read())
            _run_migrations(conn)
        finally:
            conn.close()
        _SCHEMA_READY_PATHS.add(path)


def _has_pending_migrations(conn):
    tables = {row[0] for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    if not tables - {'sqlite_sequence'}:
        return False
    if 'schema_migrations' not in tables:
        return True
    applied = {row[0] for row in conn.execute('SELECT version FROM schema_migrations')}
    migration_dir = os.path.join(os.path.dirname(__file__), 'migrations')
    expected = {int(name[:3]) for name in os.listdir(migration_dir)
                if name.endswith('.py') and name[:3].isdigit()}
    return not expected.issubset(applied)


def _preflight_legacy_data(conn):
    """Reject legacy rows that would violate new hard constraints before writes."""
    tables = {row[0] for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    if 'product_variants' in tables:
        duplicate = conn.execute('''SELECT product_id,color,size,GROUP_CONCAT(id) AS ids
            FROM product_variants GROUP BY product_id,color,size HAVING COUNT(*)>1 LIMIT 1''').fetchone()
        if duplicate:
            raise ValueError(
                'Không thể áp migration: product_variants có trùng '
                f"product_id={duplicate['product_id']}, color={duplicate['color']!r}, "
                f"size={duplicate['size']!r} (id: {duplicate['ids']}). "
                'Hãy hợp nhất tồn kho và cập nhật order_items/inventory_logs thủ công rồi chạy lại.'
            )
    if 'orders' in tables:
        invalid = conn.execute("SELECT id,status FROM orders WHERE status NOT IN "
            "('PENDING_PAYMENT','PAID','CANCELLED','SHIPPING','DELIVERED','REFUNDED') LIMIT 1").fetchone()
        if invalid:
            raise ValueError(
                f"Không thể áp migration: orders.id={invalid['id']} có status={invalid['status']!r}. "
                'Hãy chuyển sang trạng thái hợp lệ hoặc xử lý bản ghi rồi chạy lại.'
            )
    if 'payments' in tables:
        invalid = conn.execute("SELECT id,status FROM payments WHERE status NOT IN "
            "('PENDING','SUCCESS','FAILED','CANCELLED','REFUNDED') LIMIT 1").fetchone()
        if invalid:
            raise ValueError(
                f"Không thể áp migration: payments.id={invalid['id']} có status={invalid['status']!r}. "
                'Hãy chuyển sang trạng thái hợp lệ hoặc xử lý bản ghi rồi chạy lại.'
            )


def _backup_database(conn, path):
    """Create a consistent SQLite backup before touching an existing database."""
    if os.environ.get('AURA_SKIP_AUTO_BACKUP') == '1':
        return None
    existing_tables = conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' LIMIT 1").fetchone()
    if not existing_tables:
        return None
    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S_%fZ')
    backup_path = f'{path}.bak-{stamp}'
    destination = sqlite3.connect(backup_path)
    try:
        conn.backup(destination)
    finally:
        destination.close()
    backups = sorted(
        (os.path.join(os.path.dirname(path), name) for name in os.listdir(os.path.dirname(path))
         if name.startswith(os.path.basename(path) + '.bak-')),
        key=os.path.getmtime,
    )
    for old_backup in backups[:-5]:
        os.remove(old_backup)
    logger.info('Created SQLite pre-migration backup: %s', os.path.basename(backup_path))
    return backup_path


def _run_migrations(conn):
    """Apply numbered Python migrations exactly once in lexical order."""
    migrations_dir = os.path.join(os.path.dirname(__file__), 'migrations')
    applied = {row['version'] for row in conn.execute('SELECT version FROM schema_migrations')}
    for filename in sorted(name for name in os.listdir(migrations_dir) if name.endswith('.py') and name[:3].isdigit()):
        version = int(filename[:3])
        if version in applied:
            continue
        path = os.path.join(migrations_dir, filename)
        spec = importlib.util.spec_from_file_location(f'aura_migration_{version}', path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        try:
            module.migrate(conn)
            conn.execute('INSERT INTO schema_migrations(version) VALUES (?)', (version,))
            conn.commit()
        except Exception:
            conn.rollback()
            raise

def get_db_connection():
    ensure_schema()
    conn = sqlite3.connect(DB_PATH, timeout=30)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.execute("PRAGMA journal_mode = WAL")
    conn.execute("PRAGMA busy_timeout = 30000")
    conn.create_function("fold_vn", 1, fold)
    conn.create_function("normalize_size", 1, normalize_size)
    conn.create_function("has_fabric", 2, has_fabric)
    return conn


def write_admin_audit(user_id, action, entity, entity_id, old_value, new_value, conn=None):
    """Write a compact JSON audit entry; caller may include it in a transaction."""
    own_connection = conn is None
    conn = conn or get_db_connection()
    try:
        conn.execute('''INSERT INTO admin_audit_logs
            (user_id,action,entity,entity_id,old_value,new_value) VALUES (?,?,?,?,?,?)''',
            (user_id, action, entity, entity_id,
             json.dumps(old_value, ensure_ascii=False, sort_keys=True),
             json.dumps(new_value, ensure_ascii=False, sort_keys=True)))
        if own_connection:
            conn.commit()
    finally:
        if own_connection:
            conn.close()

def init_db():
    ensure_schema()
    seed_sample_data()


_expiry_scheduler_started = False
_expiry_scheduler_lock = threading.Lock()
_expiry_scheduler_thread = None
_expiry_scheduler_stop = None


def start_order_expiry_scheduler(on_expired=None):
    """Start one lightweight daemon that expires unpaid orders every minute."""
    global _expiry_scheduler_started, _expiry_scheduler_thread, _expiry_scheduler_stop
    if os.environ.get('DISABLE_ORDER_EXPIRY_SCHEDULER') == '1' or os.environ.get('APP_ENV', '').lower() == 'test':
        return
    # Flask's debug reloader imports the app in a monitor process and a worker.
    if os.environ.get('FLASK_DEBUG') == '1' and os.environ.get('WERKZEUG_RUN_MAIN') != 'true':
        return
    with _expiry_scheduler_lock:
        if _expiry_scheduler_started:
            return _expiry_scheduler_thread
        _expiry_scheduler_started = True
        stop_event = threading.Event()
        _expiry_scheduler_stop = stop_event

    def run():
        while not stop_event.is_set():
            try:
                expired_count = expire_pending_orders()
                if expired_count and callable(on_expired):
                    on_expired(expired_count)
            except Exception:
                logger.exception('Pending order expiry sweep failed')
            stop_event.wait(60)
    _expiry_scheduler_thread = threading.Thread(target=run, name='order-expiry-scheduler', daemon=True)
    _expiry_scheduler_thread.start()
    return _expiry_scheduler_thread


def stop_order_expiry_scheduler(timeout=2):
    """Stop and join the daemon scheduler; intended for controlled shutdown/tests."""
    global _expiry_scheduler_started, _expiry_scheduler_thread, _expiry_scheduler_stop
    with _expiry_scheduler_lock:
        stop_event, thread = _expiry_scheduler_stop, _expiry_scheduler_thread
        if stop_event:
            stop_event.set()
    if thread and thread.is_alive() and thread is not threading.current_thread():
        thread.join(timeout=max(0, timeout))
    with _expiry_scheduler_lock:
        if thread is None or not thread.is_alive():
            _expiry_scheduler_started = False
            _expiry_scheduler_thread = None
            _expiry_scheduler_stop = None


def seed_sample_data():
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Bỏ qua seed khi catalog đã có ít nhất một sản phẩm.
    cursor.execute("SELECT COUNT(*) FROM products")
    if cursor.fetchone()[0] > 0:
        conn.close()
        return

    # 1. Seed Categories
    categories = [
        ("Áo Nam", "ao-nam", "Các loại áo sơ mi, áo polo, áo thun nam cao cấp"),
        ("Quần Nam", "quan-nam", "Quần âu, quần kaki, quần jean nam trẻ trung, thanh lịch"),
        ("Áo Khoác", "ao-khoac", "Áo khoác blazer, áo khoác gió thể thao nam nữ chống nước"),
        ("Đầm & Váy Nữ", "dam-vay-nu", "Đầm lụa, chân váy chữ A, thiết kế tôn dáng công sở và dạ tiệc")
    ]
    cursor.executemany(
        "INSERT OR IGNORE INTO categories (name, slug, description) VALUES (?, ?, ?)",
        categories,
    )
    category_ids = {
        row["slug"]: row["id"]
        for row in cursor.execute("SELECT id, slug FROM categories").fetchall()
    }
    
    # 2. Seed Products
    products = [
        (
            1, # Áo Nam
            "Áo Sơ Mi Nam Oxford Slimfit Tay Dài",
            "ao-so-mi-oxford-slimfit",
            399000,
            349000,
            "100% Cotton Oxford dệt sợi đôi, thấm hút mồ hôi, bề mặt đứng form, chống nhăn nhẹ.",
            "Công sở, Dự tiệc nhẹ, Đi phỏng vấn, Đi làm hàng ngày.",
            "Size S: 1m55-1m64 (50-57kg) | Size M: 1m65-1m72 (58-65kg) | Size L: 1m70-1m78 (66-74kg) | Size XL: 1m75-1m85 (75-85kg)",
            "Áo sơ mi Oxford kinh điển với cổ button-down lịch lãm. Form Slimfit tôn dáng, dễ dàng phối cùng quần tây hoặc quần jean.",
            "https://images.unsplash.com/photo-1596755094514-f87e34085b2c?w=600&auto=format&fit=crop&q=80"
        ),
        (
            1, # Áo Nam
            "Áo Thun Nam Cổ Tròn Cotton Compact 260GSM",
            "ao-thun-cotton-compact-260gsm",
            250000,
            199000,
            "100% Cotton Compact chải kỹ, định lượng dày dặn 260GSM, co giãn 4 chiều, không xù lông.",
            "Streetwear, Dạo phố, Thể thao, Năng động hàng ngày.",
            "Size S: 1m50-1m62 (48-55kg) | Size M: 1m63-1m70 (56-64kg) | Size L: 1m71-1m77 (65-73kg) | Size XL: 1m78-1m85 (74-84kg)",
            "Chiếc áo thun basic không thể thiếu trong tủ đồ. Bề mặt vải mịn mượt, giữ form cổ áo sau nhiều lần giặt.",
            "https://images.unsplash.com/photo-1521572267360-ee0c2909d518?w=600&auto=format&fit=crop&q=80"
        ),
        (
            2, # Quần Nam
            "Quần Tây Âu Nam Dáng Tapered Co Giãn Cao Cấp",
            "quan-tay-au-tapered-nam",
            480000,
            420000,
            "Vải Tuyết Mưa pha Spandex co giãn nhẹ, giữ ly sắc nét, không nhăn, không bám bụi.",
            "Công sở, Hội nghị, Đám cưới, Sự kiện trang trọng.",
            "Size S (29): 1m60-1m67 (52-58kg) | Size M (30): 1m68-1m74 (59-66kg) | Size L (31-32): 1m72-1m78 (67-75kg) | Size XL (33): 1m76-1m84 (76-85kg)",
            "Quần âu may đo tỉ mỉ, ống tapered gọn gàng tôn chiều cao. Đai lưng thiết kế đệm thun co giãn thông minh.",
            "https://images.unsplash.com/photo-1473966968600-fa801b869a1a?w=600&auto=format&fit=crop&q=80"
        ),
        (
            2, # Quần Nam
            "Quần Jean Nam Dáng Slimfit Denim Indigo Nhật Bản",
            "quan-jean-nam-slimfit-indigo",
            520000,
            469000,
            "Denim 12.5oz cotton nguyên bản pha 2% elastane, wash màu Indigo sâu, co giãn thoải mái.",
            "Cá tính, Dạo phố, Đi chơi cuối tuần, Phối áo thun.",
            "Size S (29): 1m58-1m66 (50-57kg) | Size M (30): 1m67-1m73 (58-65kg) | Size L (31): 1m72-1m77 (66-74kg) | Size XL (32): 1m76-1m85 (75-84kg)",
            "Quần jeans phong cách trẻ trung hiện đại, đũng quần thoải mái, giữ màu bền bỉ qua thời gian.",
            "https://images.unsplash.com/photo-1542272604-780c96856592?w=600&auto=format&fit=crop&q=80"
        ),
        (
            3, # Áo Khoác
            "Áo Khoác Blazer Nam Hàn Quốc 2 Khuy Form Relaxed",
            "ao-khoac-blazer-nam-han-quoc",
            750000,
            680000,
            "Chất liệu dạ kẻ chìm pha sợi rayon thoáng khí, lớp lót lụa habutai cao cấp.",
            "Smart Casual, Dự tiệc, Cà phê cuối tuần, Hẹn hò.",
            "Size M: 1m65-1m73 (58-66kg) | Size L: 1m72-1m79 (67-76kg) | Size XL: 1m78-1m86 (77-86kg)",
            "Mẫu blazer thời thượng mang đậm phong cách Hàn Quốc. Cầu vai đệm mỏng tự nhiên, dễ phối cả áo thun lẫn sơ mi.",
            "https://images.unsplash.com/photo-1507679799987-c73779587ccf?w=600&auto=format&fit=crop&q=80"
        ),
        (
            3, # Áo Khoác
            "Áo Khoác Gió Nam Nữ 2 Lớp Chống Nước GORE-TEX Like",
            "ao-khoac-gio-2-lop-chong-nuoc",
            420000,
            360000,
            "Vải dù micro-polyester tráng màng kháng nước 10.000mm, cản gió 100%, lót lưới thoáng khí.",
            "Đi phượt, Thể thao ngoài trời, Đi mưa gió nhẹ, Chạy xe máy.",
            "Size S: 1m50-1m60 (45-53kg) | Size M: 1m60-1m68 (54-63kg) | Size L: 1m68-1m76 (64-73kg) | Size XL: 1m75-1m85 (74-85kg)",
            "Áo khoác gió đa năng tiện dụng quanh năm. Có mũ trùm tháo rời, khóa kéo phủ màng chống thấm nước an toàn.",
            "https://images.unsplash.com/photo-1548883354-7622d03aca27?w=600&auto=format&fit=crop&q=80"
        ),
        (
            4, # Đầm & Váy Nữ
            "Đầm Suông Nữ Lụa Xước Cổ Chữ V Sang Trọng",
            "dam-suong-nu-lua-xuoc-co-v",
            590000,
            490000,
            "Chất lụa xước ánh nhung mờ cao cấp, rũ mềm mại, không nhăn, độ co giãn nhẹ.",
            "Dự tiệc cưới, Sự kiện, Dạo phố, Hẹn hò thanh lịch.",
            "Size S: 1m52-1m60 (45-51kg, eo 64-68cm) | Size M: 1m58-1m65 (52-57kg, eo 69-73cm) | Size L: 1m62-1m70 (58-65kg, eo 74-78cm)",
            "Đầm thiết kế dáng suông che khuyết điểm vòng hai cực tốt. Cổ chữ V thanh thoát tôn bờ xương quai xanh quyến rũ.",
            "https://images.unsplash.com/photo-1595777457583-95e059d581b8?w=600&auto=format&fit=crop&q=80"
        ),
        (
            4, # Đầm & Váy Nữ
            "Chân Váy Chữ A Lưng Cao Xếp Ly Dáng Dài",
            "chan-vay-chu-a-lung-cao-xep-ly",
            380000,
            320000,
            "Chất vải tuyết hàn dập ly nhiệt bền bỉ, dày dặn đứng form, lót quần bên trong an toàn.",
            "Công sở, Giáo viên, Đi học, Dạo phố dịu dàng.",
            "Size S: 1m50-1m58 (44-50kg, eo 62-66cm) | Size M: 1m56-1m64 (51-56kg, eo 67-71cm) | Size L: 1m62-1m68 (57-63kg, eo 72-76cm)",
            "Chân váy chữ A kinh điển giúp hack dáng kéo dài chân. Dễ dàng phối cùng áo sơ mi, áo len mỏng hay áo thun ôm.",
            "https://images.unsplash.com/photo-1583496661160-fb5886a0aaaa?w=600&auto=format&fit=crop&q=80"
        )
    ]

    category_slug_by_seed_id = {
        1: "ao-nam", 2: "quan-nam", 3: "ao-khoac", 4: "dam-vay-nu",
    }
    products = [
        (category_ids[category_slug_by_seed_id[product[0]]], *product[1:])
        for product in products
    ]
    cursor.executemany("""
        INSERT INTO products 
        (category_id, name, slug, price, discount_price, material, style, size_guide, description, image_url)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, products)

    # 3. Seed Product Variants (SKUs)
    variants = [
        # Áo Sơ Mi Nam Oxford (ID: 1)
        (1, "OXF-WHT-S", "Trắng", "S", 15),
        (1, "OXF-WHT-M", "Trắng", "M", 25),
        (1, "OXF-WHT-L", "Trắng", "L", 20),
        (1, "OXF-WHT-XL", "Trắng", "XL", 12),
        (1, "OXF-BLU-M", "Xanh Nhạt", "M", 18),
        (1, "OXF-BLU-L", "Xanh Nhạt", "L", 15),

        # Áo Thun Cotton Compact (ID: 2)
        (2, "TSH-BLK-M", "Đen", "M", 30),
        (2, "TSH-BLK-L", "Đen", "L", 25),
        (2, "TSH-WHT-M", "Trắng", "M", 35),
        (2, "TSH-WHT-L", "Trắng", "L", 28),
        (2, "TSH-GRY-L", "Xám Tiêu", "L", 14),

        # Quần Tây Âu Tapered (ID: 3)
        (3, "PNT-BLK-S", "Đen", "S", 10),
        (3, "PNT-BLK-M", "Đen", "M", 20),
        (3, "PNT-BLK-L", "Đen", "L", 18),
        (3, "PNT-NVY-M", "Xanh Navy", "M", 15),
        (3, "PNT-NVY-L", "Xanh Navy", "L", 12),

        # Quần Jean Nam Indigo (ID: 4)
        (4, "JEA-IND-M", "Xanh Indigo", "M", 20),
        (4, "JEA-IND-L", "Xanh Indigo", "L", 22),
        (4, "JEA-IND-XL", "Xanh Indigo", "XL", 10),

        # Áo Khoác Blazer Nam (ID: 5)
        (5, "BLZ-BEG-M", "Màu Be", "M", 8),
        (5, "BLZ-BEG-L", "Màu Be", "L", 12),
        (5, "BLZ-BLK-L", "Đen", "L", 10),

        # Áo Khoác Gió 2 Lớp (ID: 6)
        (6, "WND-BLK-M", "Đen", "M", 20),
        (6, "WND-BLK-L", "Đen", "L", 25),
        (6, "WND-NVY-L", "Xanh Đen", "L", 15),

        # Đầm Suông Nữ Lụa Xước (ID: 7)
        (7, "DRS-RED-S", "Đỏ Rượu", "S", 10),
        (7, "DRS-RED-M", "Đỏ Rượu", "M", 15),
        (7, "DRS-BEG-M", "Be Ánh Kim", "M", 12),

        # Chân Váy Chữ A (ID: 8)
        (8, "SKT-BLK-S", "Đen", "S", 14),
        (8, "SKT-BLK-M", "Đen", "M", 18),
        (8, "SKT-BRN-M", "Nâu Tây", "M", 15)
    ]

    cursor.executemany("""
        INSERT INTO product_variants (product_id, sku, color, size, stock_quantity)
        VALUES (?, ?, ?, ?, ?)
    """, variants)

    conn.commit()
    conn.close()
    logger.info("Database initialized and sample data seeded successfully")

# ========================================================
# CÁC HÀM MÔ PHỎNG STORED PROCEDURE & ACID TRANSACTIONS
# ========================================================

def sp_create_order_and_deduct_stock(customer_info, cart_items, payment_method="VIRTUAL_SANDBOX",customer_user_id=None, *, coupon=None, request_key=None):
    """
    Thủ tục mô phỏng Stored Procedure tạo đơn hàng và trừ kho an toàn (ACID Transaction).
    Nếu bất kỳ biến thể nào không đủ tồn kho, Transaction sẽ ROLLBACK ngay lập tức.
    """
    expire_pending_orders()
    if not isinstance(cart_items, list) or not 1 <= len(cart_items) <= 30:
        return {'success': False, 'error': 'Giỏ hàng phải có từ 1 đến 30 dòng.'}

    quantities = {}
    for item in cart_items:
        if not isinstance(item, dict):
            return {'success': False, 'error': 'Dữ liệu sản phẩm trong giỏ không hợp lệ.'}
        variant_id, quantity = item.get('variant_id'), item.get('quantity')
        if type(variant_id) is not int or variant_id < 1:
            return {'success': False, 'error': 'Mã biến thể phải là số nguyên dương.'}
        if type(quantity) is not int or not 1 <= quantity <= 20:
            return {'success': False, 'error': 'Số lượng mỗi sản phẩm phải từ 1 đến 20.'}
        quantities[variant_id] = quantities.get(variant_id, 0) + quantity
        if quantities[variant_id] > 20:
            return {'success': False, 'error': 'Tổng số lượng mỗi biến thể không được vượt quá 20.'}

    customer_info = customer_info if isinstance(customer_info, dict) else {}
    name = str(customer_info.get('name') or '').strip()
    phone = str(customer_info.get('phone') or '').strip()
    address = str(customer_info.get('address') or '').strip()
    if not name or not phone or not address:
        return {'success': False, 'error_code': 'INVALID_CHECKOUT', 'error': 'Thiếu tên, số điện thoại hoặc địa chỉ.'}
    if payment_method not in ('ZALOPAY_SANDBOX', 'MOMO_SANDBOX', 'VIRTUAL_SANDBOX', 'COD'):
        return {'success': False, 'error_code': 'INVALID_CHECKOUT', 'error': 'Phương thức thanh toán không hợp lệ.'}
    fingerprint = None
    if request_key:
        payload = (name, phone, address, payment_method, sorted(quantities.items()), coupon)
        fingerprint = hashlib.sha256(json.dumps(payload, ensure_ascii=False).encode()).hexdigest()
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("BEGIN IMMEDIATE")
        if fingerprint:
            previous = cursor.execute("""SELECT a.request_hash,o.id AS order_id,o.order_code,o.status,
                    o.total_amount,p.transaction_code,c.code AS coupon_code,c.discount
                FROM checkout_attempts a JOIN orders o ON o.id=a.order_id
                JOIN payments p ON p.order_id=o.id LEFT JOIN order_coupons c ON c.order_id=o.id
                WHERE a.user_id=? AND a.request_key=? ORDER BY p.id LIMIT 1""",
                (customer_user_id, request_key)).fetchone()
            if previous:
                if previous['request_hash'] != fingerprint:
                    return {'success': False, 'error_code': 'CHECKOUT_KEY_CONFLICT',
                            'error': 'Mã yêu cầu đã dùng cho giỏ hàng hoặc thông tin khác.'}
                receipt = dict(previous)
                del receipt['request_hash']
                return {'success': True, 'duplicate': True, **receipt}
        if customer_user_id is not None:
            pending = cursor.execute("""SELECT COUNT(*) FROM customer_order_links l
                JOIN orders o ON o.id=l.order_id WHERE l.user_id=? AND o.status='PENDING_PAYMENT'""",
                (customer_user_id,)).fetchone()[0]
            max_pending = int(os.environ.get('MAX_PENDING_ORDERS_PER_USER', '3'))
            if pending >= max_pending:
                conn.rollback()
                return {'success': False, 'error_code': 'PENDING_ORDER_LIMIT',
                        'error': f'Bạn chỉ được có tối đa {max_pending} đơn chờ thanh toán cùng lúc.'}
        total_amount = 0
        validated_items = []
        for variant_id, qty in quantities.items():
            cursor.execute("""
                SELECT pv.id, pv.stock_quantity, pv.sku, p.name, p.discount_price, p.price
                FROM product_variants pv JOIN products p ON pv.product_id = p.id
                WHERE pv.id = ? AND p.is_published = 1
            """, (variant_id,))
            variant = cursor.fetchone()
            if not variant:
                raise ValueError(f"Biến thể mã ID {variant_id} không tồn tại hoặc không còn bán.")
            if variant['stock_quantity'] < qty:
                raise ValueError(
                    f"Sản phẩm '{variant['name']} ({variant['sku']})' chỉ còn "
                    f"{variant['stock_quantity']} chiếc, không đủ {qty} chiếc yêu cầu."
                )
            price = int(round(variant['discount_price'] if variant['discount_price'] is not None else variant['price']))
            subtotal = price * qty
            total_amount += subtotal
            validated_items.append({
                'variant_id': variant_id, 'quantity': qty,
                'unit_price': price, 'subtotal': subtotal,
            })

        discount = 0
        if coupon:
            try:
                coupon_id, discount = discount_for(conn, coupon, total_amount)
            except ValueError as exc:
                conn.rollback()
                return {'success': False, 'error_code': 'INVALID_COUPON', 'error': str(exc)}
            total_amount -= discount

        order_code = f"ORD-{uuid.uuid4().hex[:10].upper()}"
        cursor.execute("""
            INSERT INTO orders (order_code, customer_name, customer_phone, customer_address,
                                total_amount, status, payment_method)
            VALUES (?, ?, ?, ?, ?, 'PENDING_PAYMENT', ?)
        """, (
            order_code, name, phone, address,
            total_amount, payment_method,
        ))
        order_id = cursor.lastrowid
        for item in validated_items:
            cursor.execute("""
                UPDATE product_variants SET stock_quantity = stock_quantity - ?
                WHERE id = ? AND stock_quantity >= ?
            """, (item['quantity'], item['variant_id'], item['quantity']))
            if cursor.rowcount != 1:
                raise ValueError('Tồn kho vừa thay đổi. Vui lòng kiểm tra giỏ hàng và thử lại.')
            cursor.execute("""
                INSERT INTO order_items (order_id, variant_id, quantity, unit_price, subtotal)
                VALUES (?, ?, ?, ?, ?)
            """, (order_id, item['variant_id'], item['quantity'], item['unit_price'], item['subtotal']))

        trans_code = f"TRX-{uuid.uuid4().hex[:10].upper()}"
        cursor.execute(
            "INSERT INTO payments (order_id, transaction_code, amount, status) VALUES (?, ?, ?, 'PENDING')",
            (order_id, trans_code, total_amount),
        )
        if customer_user_id is not None:
            cursor.execute(
                "INSERT INTO customer_order_links (order_id, user_id) VALUES (?, ?)",
                (order_id, customer_user_id),
            )
        if coupon:
            cursor.execute("INSERT INTO order_coupons VALUES (?,?,?,?)", (order_id, coupon_id, coupon, discount))
        if fingerprint:
            cursor.execute("INSERT INTO checkout_attempts VALUES (?,?,?,?)",
                           (customer_user_id, request_key, fingerprint, order_id))
        conn.commit()
        return {
            'success': True, 'order_id': order_id, 'order_code': order_code,
            'transaction_code': trans_code, 'total_amount': total_amount,
            **({'coupon_code': coupon, 'discount': discount} if coupon else {}),
        }
    except ValueError as e:
        conn.rollback()
        return {'success': False, 'error': str(e)}
    except Exception:
        conn.rollback()
        logger.exception("Order creation failed")
        return {'success': False, 'error': 'Không thể tạo đơn hàng. Vui lòng thử lại.'}
    finally:
        conn.close()

def sp_process_payment_webhook(transaction_code, status="SUCCESS", *, customer_user_id=None):
    """
    Thủ tục xử lý Webhook khi cổng thanh toán ảo trả về kết quả (SUCCESS / CANCELLED / FAILED)
    """
    if status not in ('SUCCESS', 'CANCELLED', 'FAILED'):
        return {'success': False, 'error_code': 'INVALID_STATUS', 'error': 'Trạng thái thanh toán không hợp lệ.'}
    requested_order_status = 'PAID' if status == 'SUCCESS' else 'CANCELLED'
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("BEGIN IMMEDIATE")
        cursor.execute("""
            SELECT p.order_id, p.status, o.status AS order_status
            FROM payments p
            JOIN orders o ON o.id = p.order_id
            LEFT JOIN customer_order_links l ON l.order_id = p.order_id
            WHERE p.transaction_code = ? AND (? IS NULL OR l.user_id = ?)
        """, (transaction_code, customer_user_id, customer_user_id))
        payment = cursor.fetchone()
        if not payment:
            return {'success': False, 'error_code': 'PAYMENT_NOT_FOUND', 'error': 'Không tìm thấy giao dịch của bạn.'}

        if payment['status'] != 'PENDING' or payment['order_status'] != 'PENDING_PAYMENT':
            conn.commit()
            if payment['status'] != status or payment['order_status'] != requested_order_status:
                return {'success': False, 'error_code': 'CONFLICTING_STATUS',
                        'error': f"Đơn hàng đã ở trạng thái {payment['order_status']}; không thể chuyển sang {requested_order_status}.",
                        'http_status': 409}
            return {
                'success': True, 'duplicate': True,
                'order_id': payment['order_id'], 'new_status': payment['order_status'],
            }

        order_id = payment['order_id']
        if cursor.execute('SELECT 1 FROM gateway_attempts WHERE order_id=?', (order_id,)).fetchone():
            return {'success': False, 'error_code': 'CONFLICTING_STATUS', 'error': 'Đơn sandbox chính thức phải đối soát qua nhà cung cấp.', 'http_status': 409}

        # Cập nhật bảng payments
        cursor.execute("""
            UPDATE payments 
            SET status = ?
            WHERE transaction_code = ? AND status = 'PENDING'
        """, (status, transaction_code))
        if cursor.rowcount != 1:
            conn.rollback()
            return {'success': False, 'error_code': 'PAYMENT_ALREADY_PROCESSED', 'error': 'Giao dịch đã được xử lý.'}

        # Cập nhật trạng thái đơn hàng (sẽ kích hoạt trigger trg_track_order_status)
        new_order_status = 'PAID' if status == 'SUCCESS' else 'CANCELLED'
        cursor.execute("""
            UPDATE orders 
            SET status = ?
            WHERE id = ? AND status = 'PENDING_PAYMENT'
        """, (new_order_status, order_id))
        if cursor.rowcount != 1:
            conn.rollback()
            return {'success': False, 'error_code': 'PAYMENT_ALREADY_PROCESSED', 'error': 'Đơn hàng đã được xử lý.'}

        # Hoàn tồn kho một lần khi giao dịch không thành công.
        if status in ('CANCELLED', 'FAILED'):
            cursor.execute("SELECT variant_id, quantity FROM order_items WHERE order_id = ?", (order_id,))
            items = cursor.fetchall()
            for it in items:
                cursor.execute("""
                    UPDATE product_variants 
                    SET stock_quantity = stock_quantity + ?
                    WHERE id = ?
                """, (it['quantity'], it['variant_id']))

        conn.commit()
        return {'success': True, 'duplicate': False, 'order_id': order_id, 'new_status': new_order_status}
    except Exception:
        conn.rollback()
        logger.exception("Payment callback processing failed")
        return {'success': False, 'error_code': 'DATABASE_ERROR', 'error': 'Không thể cập nhật giao dịch.'}
    finally:
        conn.close()

def expire_pending_orders(now=None):
    """Cancel pending payments older than 15 minutes through the webhook path."""
    current_time = now or datetime.now(timezone.utc)
    cutoff = (current_time - timedelta(minutes=15)).strftime('%Y-%m-%d %H:%M:%S')
    conn = get_db_connection()
    try:
        expired = conn.execute("""
            SELECT p.transaction_code, l.user_id
            FROM payments p
            JOIN orders o ON o.id = p.order_id
            LEFT JOIN customer_order_links l ON l.order_id = o.id
            WHERE p.status = 'PENDING' AND o.status = 'PENDING_PAYMENT'
              AND o.created_at <= ?
              AND NOT EXISTS (SELECT 1 FROM gateway_attempts a WHERE a.order_id=o.id)
        """, (cutoff,)).fetchall()
    finally:
        conn.close()

    count = 0
    for payment in expired:
        result = sp_process_payment_webhook(
            payment['transaction_code'], 'CANCELLED', customer_user_id=payment['user_id']
        )
        if result.get('success') and not result.get('duplicate'):
            count += 1
    return count


def get_published_rag_catalog(conn=None):
    """Return only the relatively stable text used to build the lexical RAG index."""
    own_connection = conn is None
    conn = conn or get_db_connection()
    try:
        rows = conn.execute("""
            SELECT p.id, p.name, c.name AS category_name,
                   p.material, p.style, p.description
            FROM products p JOIN categories c ON c.id=p.category_id
            WHERE p.is_published=1 ORDER BY p.id
        """).fetchall()
        return [dict(row) for row in rows]
    finally:
        if own_connection:
            conn.close()


def get_all_products(category_id=None, search=None):
    """Lấy danh sách sản phẩm kèm tổng số lượng tồn kho và các biến thể"""
    conn = get_db_connection()
    cursor = conn.cursor()
    conn.execute("BEGIN")
    
    query = """
        SELECT p.*, c.name as category_name,
               COALESCE(SUM(pv.stock_quantity), 0) as total_stock
        FROM products p
        JOIN categories c ON p.category_id = c.id
        LEFT JOIN product_variants pv ON p.id = pv.product_id
        WHERE p.is_published = 1
    """
    params = []
    
    if category_id:
        query += " AND p.category_id = ?"
        params.append(category_id)
    if search:
        query += " AND (fold_vn(p.name) LIKE ? ESCAPE '\\' OR fold_vn(p.material) LIKE ? ESCAPE '\\' OR fold_vn(p.style) LIKE ? ESCAPE '\\')"
        escaped = fold(search).replace('\\', '\\\\').replace('%', '\\%').replace('_', '\\_')
        term = f"%{escaped}%"
        params.extend([term, term, term])
        
    query += " GROUP BY p.id ORDER BY p.id ASC"
    
    cursor.execute(query, params)
    products = [dict(row) for row in cursor.fetchall()]
    
    by_id = {p["id"]: p for p in products}
    for product in products:
        product["variants"] = []
    for row in conn.execute("""
        SELECT v.* FROM product_variants v
        JOIN products p ON p.id = v.product_id
        WHERE p.is_published = 1 ORDER BY v.id
    """):
        product = by_id.get(row["product_id"])
        if product is not None:
            product["variants"].append(dict(row))

    conn.close()
    return products

def get_product_by_id(product_id):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT p.*, c.name as category_name
        FROM products p
        JOIN categories c ON p.category_id = c.id
        WHERE p.id = ?
    """, (product_id,))
    row = cursor.fetchone()
    if not row:
        conn.close()
        return None
    product = dict(row)
    cursor.execute("SELECT * FROM product_variants WHERE product_id = ?", (product_id,))
    product['variants'] = [dict(v) for v in cursor.fetchall()]
    conn.close()
    return product

def get_db_stats():
    """Hàm thống kê phục vụ giảng viên kiểm tra Database, Trigger, Order logs"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("SELECT COUNT(*) FROM products")
    total_products = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(*) FROM product_variants")
    total_variants = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(*) FROM orders")
    total_orders = cursor.fetchone()[0]
    
    cursor.execute("SELECT * FROM order_status_history ORDER BY changed_at DESC LIMIT 5")
    recent_status_logs = [dict(r) for r in cursor.fetchall()]
    
    cursor.execute("SELECT * FROM inventory_logs ORDER BY created_at DESC LIMIT 5")
    recent_inventory_logs = [dict(r) for r in cursor.fetchall()]

    conn.close()
    return {
        'total_products': total_products,
        'total_variants': total_variants,
        'total_orders': total_orders,
        'recent_status_logs': recent_status_logs,
        'recent_inventory_logs': recent_inventory_logs
    }


# ========================================================
# QUẢN LÝ TÀI KHOẢN (ADMIN / CUSTOMER)
# ========================================================

def _hash_password(password):
    """PBKDF2-HMAC-SHA256 với salt ngẫu nhiên; không lưu mật khẩu gốc."""
    iterations = 600_000
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac('sha256', password.encode('utf-8'), salt, iterations)
    return f"pbkdf2_sha256${iterations}${salt.hex()}${digest.hex()}"

def _check_password(password, stored_hash):
    try:
        scheme, iter_text, salt_hex, digest_hex = stored_hash.split('$')
        if scheme != 'pbkdf2_sha256':
            return False
        calculated = hashlib.pbkdf2_hmac(
            'sha256', password.encode('utf-8'), bytes.fromhex(salt_hex), int(iter_text)
        )
        return hmac.compare_digest(calculated, bytes.fromhex(digest_hex))
    except (ValueError, AttributeError, TypeError):
        return False


_DUMMY_PASSWORD_HASH = _hash_password('unusable-dummy-password')

def _create_user_with_role(email, password, full_name, phone=None, role='CUSTOMER'):
    """Internal account creation shared by the public CUSTOMER flow and CLI seeder."""
    email = (email or '').strip().lower()
    full_name = (full_name or '').strip()
    if role not in ('ADMIN', 'STAFF', 'CUSTOMER'):
        return {'success': False, 'error': 'Vai trò tài khoản không hợp lệ'}
    if not email or '@' not in email or len(email) > 254:
        return {'success': False, 'error': 'Email không hợp lệ'}
    if len(password or '') < 8:
        return {'success': False, 'error': 'Mật khẩu phải có ít nhất 8 ký tự'}
    if not full_name:
        return {'success': False, 'error': 'Vui lòng nhập họ tên'}

    conn = get_db_connection()
    try:
        cur = conn.execute(
            "INSERT INTO users (email, password_hash, full_name, phone, role) "
            "VALUES (?, ?, ?, ?, ?)",
            (email, _hash_password(password), full_name, phone, role)
        )
        conn.commit()
        return {'success': True, 'user_id': cur.lastrowid}
    except sqlite3.IntegrityError:
        conn.rollback()
        return {'success': False, 'error': 'Email đã được đăng ký'}
    finally:
        conn.close()


def create_user(email, password, full_name, phone=None):
    """Public registration always creates CUSTOMER and cannot select a role."""
    return _create_user_with_role(email, password, full_name, phone, role='CUSTOMER')

def get_user_by_email(email):
    """Dành cho backend; kết quả có password_hash, không gửi thẳng về frontend."""
    conn = get_db_connection()
    try:
        row = conn.execute(
            'SELECT * FROM users WHERE email = ?', ((email or '').strip().lower(),)
        ).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()

def verify_user(email, password):
    """Xác thực; chỉ trả dữ liệu công khai, không trả password_hash."""
    user = get_user_by_email(email)
    if not user:
        _check_password(password or '', _DUMMY_PASSWORD_HASH)
        return None
    if not user['is_active'] or not _check_password(password or '', user['password_hash']):
        return None
    return {key: user[key] for key in ('id', 'email', 'full_name', 'phone', 'role')}


# Schema and seed are initialized by app.py; importing this module has no DB writes.
