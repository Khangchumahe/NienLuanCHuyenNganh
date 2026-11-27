import os
from pathlib import Path

import pytest


def test_pytest_database_connection_is_not_the_real_store(tmp_path):
    from database import db

    conn = db.get_db_connection()
    try:
        actual = Path(conn.execute('PRAGMA database_list').fetchone()['file']).resolve()
    finally:
        conn.close()
    real = (Path(__file__).resolve().parents[1] / 'database' / 'store.db').resolve()
    assert actual != real
    assert str(tmp_path.resolve()) in str(actual)


def test_migration_loader_invokes_real_migrate_entrypoint_and_records_version():
    from database import db

    conn = db.get_db_connection()
    try:
        versions = {row['version'] for row in conn.execute('SELECT version FROM schema_migrations')}
        columns = {row['name'] for row in conn.execute('PRAGMA table_info(llm_usage)')}
    finally:
        conn.close()
    assert 8 in versions
    assert {'logical_requests', 'llm_requests', 'rules_responses', 'degraded_responses', 'cache_hits', 'errors', 'circuit_open_count'} <= columns


def test_eval_mode_refuses_missing_explicit_database_path(monkeypatch):
    from database import db

    monkeypatch.setenv('APP_ENV', 'evaluation')
    monkeypatch.delenv('AURA_DB_PATH', raising=False)
    with pytest.raises(RuntimeError, match='AURA_DB_PATH'):
        db.ensure_schema()


def test_evaluation_cli_guard_requires_explicit_temp_database(monkeypatch):
    from evaluation.safety import require_explicit_temp_db

    monkeypatch.delenv('AURA_DB_PATH', raising=False)
    with pytest.raises(SystemExit, match='AURA_DB_PATH'):
        require_explicit_temp_db()


def test_seed_cli_refuses_default_path_in_eval_mode(monkeypatch):
    import seed_products

    monkeypatch.setenv('APP_ENV', 'test')
    monkeypatch.delenv('AURA_DB_PATH', raising=False)
    with pytest.raises(SystemExit, match='AURA_DB_PATH'):
        seed_products.main([])
