from concurrent.futures import ThreadPoolExecutor

from database import db
from database.db import create_user, get_db_connection, sp_create_order_and_deduct_stock


def test_scheduler_is_single_daemon_and_can_be_stopped(monkeypatch):
    db.stop_order_expiry_scheduler()
    monkeypatch.setenv('APP_ENV', 'production')
    monkeypatch.setenv('DISABLE_ORDER_EXPIRY_SCHEDULER', '0')
    calls = []
    monkeypatch.setattr(db, 'expire_pending_orders', lambda: calls.append('tick') or 0)
    thread = db.start_order_expiry_scheduler()
    assert thread is not None and thread.daemon
    assert db.start_order_expiry_scheduler() is thread
    assert thread.join(timeout=0.05) is None
    db.stop_order_expiry_scheduler()
    assert not thread.is_alive()
    assert calls


def test_disabled_scheduler_does_not_start_thread(monkeypatch):
    db.stop_order_expiry_scheduler()
    monkeypatch.setenv('DISABLE_ORDER_EXPIRY_SCHEDULER', '1')
    assert db.start_order_expiry_scheduler() is None
    assert db._expiry_scheduler_thread is None


def test_two_concurrent_expiry_sweeps_restore_stock_once():
    user = create_user('expiry-race@example.test', 'secure-password-123', 'Expiry Race', '0912345678')
    conn = get_db_connection()
    try:
        variant = conn.execute('SELECT id,stock_quantity FROM product_variants ORDER BY id LIMIT 1').fetchone()
        initial_stock = variant['stock_quantity']
    finally:
        conn.close()
    order = sp_create_order_and_deduct_stock(
        {'name': 'Expiry Race', 'phone': '0912345678', 'address': '12 Duong A'},
        [{'variant_id': variant['id'], 'quantity': 1}], 'COD', customer_user_id=user['user_id'])
    conn = get_db_connection()
    try:
        conn.execute("UPDATE orders SET created_at='2000-01-01 00:00:00' WHERE id=?", (order['order_id'],))
        conn.commit()
    finally:
        conn.close()
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda _: db.expire_pending_orders(), range(2)))
    assert sum(results) == 1
    conn = get_db_connection()
    try:
        assert conn.execute('SELECT stock_quantity FROM product_variants WHERE id=?', (variant['id'],)).fetchone()[0] == initial_stock
        assert conn.execute('SELECT status FROM orders WHERE id=?', (order['order_id'],)).fetchone()[0] == 'CANCELLED'
        assert conn.execute('SELECT COUNT(*) FROM inventory_logs WHERE variant_id=? AND change_quantity > 0', (variant['id'],)).fetchone()[0] == 1
    finally:
        conn.close()
