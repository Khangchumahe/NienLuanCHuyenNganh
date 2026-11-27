from database.db import get_db_connection, get_all_products


def test_schema_bootstrap_contains_social_audit_and_order_indexes():
    conn = get_db_connection()
    try:
        tables = {row['name'] for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        assert {'product_favorites', 'product_reviews', 'admin_audit_logs', 'schema_migrations'} <= tables
        indexes = {row['name'] for row in conn.execute("SELECT name FROM sqlite_master WHERE type='index'")}
        assert {'idx_order_items_order', 'idx_payments_order', 'idx_order_status_history_order', 'idx_inventory_logs_variant'} <= indexes
        order_sql = conn.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name='orders'").fetchone()['sql']
        assert 'CHECK' in order_sql and 'REFUNDED' in order_sql
        payment_sql = conn.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name='payments'").fetchone()['sql']
        assert 'CHECK' in payment_sql and 'REFUNDED' in payment_sql
        assert conn.execute('PRAGMA foreign_key_check').fetchall() == []
    finally:
        conn.close()


def test_product_search_folds_vietnamese_and_escapes_like_wildcards():
    assert get_all_products(search='ao')
    assert get_all_products(search='áo')
    assert len(get_all_products(search='%')) < len(get_all_products())
    assert get_all_products(search='_') == []
