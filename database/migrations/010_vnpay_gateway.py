"""Add VNPay to the official gateway and permit verified failures to release stock."""
VERSION = 10


def migrate(conn):
    conn.execute("BEGIN IMMEDIATE")
    conn.execute("""CREATE TABLE gateway_attempts_v10 (
        order_id INTEGER PRIMARY KEY REFERENCES orders(id),
        transaction_code TEXT NOT NULL UNIQUE REFERENCES payments(transaction_code),
        provider TEXT NOT NULL CHECK(provider IN ('momo','zalopay','vnpay')),
        merchant_id TEXT NOT NULL,
        provider_order_id TEXT NOT NULL UNIQUE,
        request_id TEXT NOT NULL,
        amount INTEGER NOT NULL CHECK(amount > 0),
        state TEXT NOT NULL CHECK(state IN ('CREATING','OPEN','UNKNOWN','VERIFIED','FAILED')),
        pay_url TEXT, qr_payload TEXT, provider_transaction_id TEXT,
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        provider_created_at TEXT,
        UNIQUE(provider,merchant_id,provider_transaction_id)
    )""")
    conn.execute("""INSERT INTO gateway_attempts_v10 (
        order_id,transaction_code,provider,merchant_id,provider_order_id,request_id,
        amount,state,pay_url,qr_payload,provider_transaction_id,created_at
    ) SELECT order_id,transaction_code,provider,merchant_id,provider_order_id,request_id,
        amount,state,pay_url,qr_payload,provider_transaction_id,created_at FROM gateway_attempts""")
    conn.execute("DROP TRIGGER trg_gateway_payment_guard")
    conn.execute("DROP TRIGGER trg_gateway_order_guard")
    conn.execute("DROP TABLE gateway_attempts")
    conn.execute("ALTER TABLE gateway_attempts_v10 RENAME TO gateway_attempts")
    conn.execute("""CREATE TRIGGER trg_gateway_payment_guard
        BEFORE UPDATE OF status ON payments
        WHEN NEW.status <> OLD.status AND EXISTS (
            SELECT 1 FROM gateway_attempts a WHERE a.order_id=OLD.order_id AND NOT (
                (a.state='VERIFIED' AND OLD.status='PENDING' AND NEW.status='SUCCESS')
                OR (a.provider='vnpay' AND a.state='FAILED' AND OLD.status='PENDING'
                    AND NEW.status='FAILED')))
        BEGIN SELECT RAISE(ABORT, 'Official sandbox payment requires provider reconciliation'); END""")
    conn.execute("""CREATE TRIGGER trg_gateway_order_guard
        BEFORE UPDATE OF status ON orders
        WHEN NEW.status <> OLD.status AND EXISTS (
            SELECT 1 FROM gateway_attempts a WHERE a.order_id=OLD.id AND NOT (
                (a.state='VERIFIED' AND (
                    (OLD.status='PENDING_PAYMENT' AND NEW.status='PAID')
                    OR (OLD.status='PAID' AND NEW.status='SHIPPING')
                    OR (OLD.status='SHIPPING' AND NEW.status='DELIVERED')))
                OR (a.provider='vnpay' AND a.state='FAILED' AND OLD.status='PENDING_PAYMENT'
                    AND NEW.status='CANCELLED')))
        BEGIN SELECT RAISE(ABORT, 'Official sandbox order requires provider reconciliation'); END""")
