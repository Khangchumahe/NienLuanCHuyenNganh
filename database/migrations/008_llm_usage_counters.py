"""Add chatbot usage outcome counters to legacy llm_usage tables."""
VERSION = 8

def migrate(conn):
    columns={row[1] for row in conn.execute('PRAGMA table_info(llm_usage)')}
    for name in ('logical_requests','llm_requests','rules_responses','degraded_responses','cache_hits','errors','circuit_open_count'):
        if name not in columns:
            conn.execute(f'ALTER TABLE llm_usage ADD COLUMN {name} INTEGER NOT NULL DEFAULT 0')
