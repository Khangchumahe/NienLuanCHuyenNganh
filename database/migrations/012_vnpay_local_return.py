"""Store server-verified VNPay Return evidence for localhost Sandbox only."""
VERSION = 12


def migrate(conn):
    conn.execute("""ALTER TABLE gateway_attempts ADD COLUMN local_return_transaction_id INTEGER
        CHECK (local_return_transaction_id IS NULL OR local_return_transaction_id > 0)""")
