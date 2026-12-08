"""Allow authenticated terminal results from the local mock gateway."""
VERSION = 11

def migrate(conn):
    conn.execute("DROP TRIGGER trg_gateway_payment_guard")
    conn.execute("DROP TRIGGER trg_gateway_order_guard")
    conn.execute("""CREATE TRIGGER trg_gateway_payment_guard
        BEFORE UPDATE OF status ON payments
        WHEN NEW.status <> OLD.status AND EXISTS (
            SELECT 1 FROM gateway_attempts a WHERE a.order_id=OLD.order_id
            AND NOT ((a.state='VERIFIED' AND OLD.status='PENDING' AND NEW.status='SUCCESS')
              OR (a.provider='momo' AND (a.result_code IS 1001 OR (a.merchant_id='AURA_LOCAL_MOCK' AND COALESCE(a.result_code IN (1005,1006,1010,1011),0))) AND a.state='UNKNOWN'
                  AND OLD.status='PENDING' AND NEW.status='FAILED'))
        )
        BEGIN SELECT RAISE(ABORT, 'Official sandbox payment requires provider reconciliation'); END""")
    conn.execute("""CREATE TRIGGER trg_gateway_order_guard
        BEFORE UPDATE OF status ON orders
        WHEN NEW.status <> OLD.status AND EXISTS (
            SELECT 1 FROM gateway_attempts a WHERE a.order_id=OLD.id
            AND NOT ((a.state='VERIFIED' AND (
                (OLD.status='PENDING_PAYMENT' AND NEW.status='PAID')
                OR (OLD.status='PAID' AND NEW.status='SHIPPING')
                OR (OLD.status='SHIPPING' AND NEW.status='DELIVERED')))
              OR (a.provider='momo' AND (a.result_code IS 1001 OR (a.merchant_id='AURA_LOCAL_MOCK' AND COALESCE(a.result_code IN (1005,1006,1010,1011),0))) AND a.state='UNKNOWN'
                  AND OLD.status='PENDING_PAYMENT' AND NEW.status='CANCELLED'))
        )
        BEGIN SELECT RAISE(ABORT, 'Official sandbox order requires provider reconciliation'); END""")
