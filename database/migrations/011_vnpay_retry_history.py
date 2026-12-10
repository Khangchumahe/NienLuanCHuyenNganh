"""Preserve failed VNPay references when the customer retries the same order."""
VERSION = 11


def migrate(conn):
    conn.execute("""CREATE TABLE IF NOT EXISTS vnpay_failed_attempts (
        provider_order_id TEXT PRIMARY KEY,
        order_id INTEGER NOT NULL REFERENCES orders(id),
        merchant_id TEXT NOT NULL,
        amount INTEGER NOT NULL CHECK(amount > 0),
        provider_transaction_id TEXT,
        provider_created_at TEXT NOT NULL,
        archived_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
    )""")
