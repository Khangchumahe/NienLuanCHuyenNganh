"""Persist delivery addresses, coupons, stock receipts and checkout attempts."""
VERSION = 13


def migrate(conn):
    conn.execute("BEGIN IMMEDIATE")
    conn.execute("""CREATE TABLE customer_addresses (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        label TEXT NOT NULL, name TEXT NOT NULL, phone TEXT NOT NULL, address TEXT NOT NULL,
        is_default INTEGER NOT NULL CHECK(is_default IN (0, 1))
    )""")
    conn.execute("CREATE INDEX customer_addresses_owner ON customer_addresses(user_id, id)")
    conn.execute("""CREATE UNIQUE INDEX customer_addresses_default ON customer_addresses(user_id)
        WHERE is_default = 1""")
    conn.execute("""CREATE TABLE coupons (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        code TEXT NOT NULL UNIQUE,
        kind TEXT NOT NULL CHECK(kind IN ('PERCENT','FIXED')),
        value INTEGER NOT NULL CHECK(value > 0 AND (kind = 'FIXED' OR value <= 100)),
        minimum INTEGER NOT NULL CHECK(minimum >= 0),
        usage_limit INTEGER CHECK(usage_limit > 0),
        active INTEGER NOT NULL CHECK(active IN (0, 1))
    )""")
    conn.execute("""CREATE TABLE order_coupons (
        order_id INTEGER PRIMARY KEY REFERENCES orders(id),
        coupon_id INTEGER NOT NULL REFERENCES coupons(id),
        code TEXT NOT NULL,
        discount INTEGER NOT NULL CHECK(discount > 0)
    )""")
    conn.execute("CREATE INDEX order_coupons_coupon ON order_coupons(coupon_id)")
    conn.execute("""CREATE TABLE stock_receipts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        reference TEXT NOT NULL UNIQUE,
        created_by INTEGER NOT NULL REFERENCES users(id),
        note TEXT NOT NULL,
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
    )""")
    conn.execute("""CREATE TABLE stock_receipt_items (
        receipt_id INTEGER NOT NULL REFERENCES stock_receipts(id),
        variant_id INTEGER NOT NULL REFERENCES product_variants(id),
        sku TEXT NOT NULL,
        quantity INTEGER NOT NULL CHECK(quantity > 0),
        PRIMARY KEY(receipt_id, variant_id)
    )""")
    conn.execute("""CREATE TABLE checkout_attempts (
        user_id INTEGER NOT NULL REFERENCES users(id),
        request_key TEXT NOT NULL,
        request_hash TEXT NOT NULL,
        order_id INTEGER NOT NULL UNIQUE REFERENCES orders(id),
        PRIMARY KEY(user_id, request_key)
    )""")
    conn.execute("""CREATE TABLE catalog_embeddings (
        product_id INTEGER PRIMARY KEY REFERENCES products(id) ON DELETE CASCADE,
        model TEXT NOT NULL, content_hash TEXT NOT NULL,
        embedding BLOB NOT NULL
    )""")

    conn.execute("""CREATE TRIGGER invalidate_product_embedding
        AFTER UPDATE OF name,category_id,material,style,description,is_published ON products
        WHEN OLD.name IS NOT NEW.name OR OLD.category_id IS NOT NEW.category_id
          OR OLD.material IS NOT NEW.material OR OLD.style IS NOT NEW.style
          OR OLD.description IS NOT NEW.description OR OLD.is_published IS NOT NEW.is_published
        BEGIN DELETE FROM catalog_embeddings WHERE product_id=NEW.id; END""")
    conn.execute("""CREATE TRIGGER invalidate_category_embeddings AFTER UPDATE OF name ON categories
        WHEN OLD.name IS NOT NEW.name
        BEGIN DELETE FROM catalog_embeddings WHERE product_id IN
            (SELECT id FROM products WHERE category_id=NEW.id); END""")
