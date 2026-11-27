def migrate(conn):
    # Constraint violations are rejected by _preflight_legacy_data before any
    # schema change. Keep table rebuilds in one transaction.
    conn.execute('PRAGMA foreign_keys=OFF')
    conn.execute('BEGIN IMMEDIATE')
    conn.execute('CREATE UNIQUE INDEX IF NOT EXISTS uq_variants_product_color_size ON product_variants(product_id,color,size)')

    # Rebuild legacy tables because SQLite cannot add CHECK constraints in place.
    conn.execute('''CREATE TABLE orders_migration (
        id INTEGER PRIMARY KEY AUTOINCREMENT, order_code TEXT NOT NULL UNIQUE,
        customer_name TEXT NOT NULL, customer_phone TEXT NOT NULL, customer_address TEXT NOT NULL,
        total_amount REAL NOT NULL,
        status TEXT NOT NULL DEFAULT 'PENDING_PAYMENT'
            CHECK(status IN ('PENDING_PAYMENT','PAID','CANCELLED','SHIPPING','DELIVERED','REFUNDED')),
        payment_method TEXT NOT NULL, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)''')
    conn.execute('''INSERT INTO orders_migration(id,order_code,customer_name,customer_phone,customer_address,
        total_amount,status,payment_method,created_at)
        SELECT id,order_code,customer_name,customer_phone,customer_address,total_amount,status,payment_method,created_at FROM orders''')
    conn.execute('DROP TABLE orders')
    conn.execute('ALTER TABLE orders_migration RENAME TO orders')

    conn.execute('''CREATE TABLE payments_migration (
        id INTEGER PRIMARY KEY AUTOINCREMENT, order_id INTEGER NOT NULL,
        transaction_code TEXT NOT NULL UNIQUE, amount REAL NOT NULL,
        payment_gateway TEXT DEFAULT 'ZALOPAY_SANDBOX_SIMULATOR',
        status TEXT NOT NULL CHECK(status IN ('PENDING','SUCCESS','FAILED','CANCELLED','REFUNDED')),
        checksum_signature TEXT, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (order_id) REFERENCES orders(id) ON DELETE CASCADE)''')
    conn.execute('''INSERT INTO payments_migration(id,order_id,transaction_code,amount,payment_gateway,status,checksum_signature,created_at)
        SELECT id,order_id,transaction_code,amount,payment_gateway,status,checksum_signature,created_at FROM payments''')
    conn.execute('DROP TABLE payments')
    conn.execute('ALTER TABLE payments_migration RENAME TO payments')
    for sql in (
        'CREATE INDEX IF NOT EXISTS idx_order_items_order ON order_items(order_id)',
        'CREATE INDEX IF NOT EXISTS idx_payments_order ON payments(order_id)',
        'CREATE INDEX IF NOT EXISTS idx_order_status_history_order ON order_status_history(order_id)',
        'CREATE INDEX IF NOT EXISTS idx_inventory_logs_variant ON inventory_logs(variant_id)',
    ):
        conn.execute(sql)
    conn.execute('DROP INDEX IF EXISTS idx_orders_code')
    conn.execute('CREATE INDEX IF NOT EXISTS idx_payments_transaction ON payments(transaction_code)')
    conn.execute('CREATE INDEX IF NOT EXISTS idx_payments_order ON payments(order_id)')
    conn.execute('''CREATE TRIGGER IF NOT EXISTS trg_track_order_status
        AFTER UPDATE OF status ON orders WHEN OLD.status <> NEW.status
        BEGIN INSERT INTO order_status_history(order_id,old_status,new_status,note)
        VALUES(NEW.id,OLD.status,NEW.status,'Auto recorded by database trigger'); END''')
    conn.commit()
    conn.execute('PRAGMA foreign_keys=ON')
