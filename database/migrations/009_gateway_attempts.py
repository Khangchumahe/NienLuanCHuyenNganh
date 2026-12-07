"""Persist official sandbox attempts and isolate them from local simulation."""
VERSION = 9

def migrate(conn):
    conn.execute("""CREATE TABLE IF NOT EXISTS gateway_attempts (
        order_id INTEGER PRIMARY KEY REFERENCES orders(id),
        transaction_code TEXT NOT NULL UNIQUE REFERENCES payments(transaction_code),
        provider TEXT NOT NULL CHECK(provider IN ('momo','zalopay')),
        merchant_id TEXT NOT NULL,
        provider_order_id TEXT NOT NULL UNIQUE,
        request_id TEXT NOT NULL,
        amount INTEGER NOT NULL CHECK(amount > 0),
        state TEXT NOT NULL CHECK(state IN ('CREATING','OPEN','UNKNOWN','VERIFIED')),
        pay_url TEXT, qr_payload TEXT, provider_transaction_id TEXT,
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        UNIQUE(provider,merchant_id,provider_transaction_id)
    )""")
    # A sandbox attempt is exclusive: existing simulator/expiry/admin paths
    # cannot settle, cancel, or refund it. VERIFIED and PAID are atomic.
    conn.execute("""CREATE TRIGGER IF NOT EXISTS trg_gateway_payment_guard
        BEFORE UPDATE OF status ON payments
        WHEN NEW.status <> OLD.status AND EXISTS (
            SELECT 1 FROM gateway_attempts a WHERE a.order_id=OLD.order_id
            AND NOT (a.state='VERIFIED' AND OLD.status='PENDING' AND NEW.status='SUCCESS')
        )
        BEGIN SELECT RAISE(ABORT, 'Official sandbox payment requires provider reconciliation'); END""")
    conn.execute("""CREATE TRIGGER IF NOT EXISTS trg_gateway_order_guard
        BEFORE UPDATE OF status ON orders
        WHEN NEW.status <> OLD.status AND EXISTS (
            SELECT 1 FROM gateway_attempts a WHERE a.order_id=OLD.id
            AND NOT (a.state='VERIFIED' AND (
                (OLD.status='PENDING_PAYMENT' AND NEW.status='PAID')
                OR (OLD.status='PAID' AND NEW.status='SHIPPING')
                OR (OLD.status='SHIPPING' AND NEW.status='DELIVERED')))
        )
        BEGIN SELECT RAISE(ABORT, 'Official sandbox order requires provider reconciliation'); END""")
