import json
import os
import sqlite3
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def _run_app_against_database(database_path):
    env = os.environ.copy()
    env.update({
        "AURA_DB_PATH": str(database_path),
        "APP_ENV": "test",
        "SECRET_KEY": "schema-bootstrap-test-secret",
        "FLASK_SECRET_KEY": "schema-bootstrap-test-secret",
        "ZALOPAY_KEY1": "schema-bootstrap-key1",
        "ZALOPAY_KEY2": "schema-bootstrap-key2",
        "GEMINI_API_KEY": "",
        "FLASK_DEBUG": "0",
        "PYTHON_DOTENV_DISABLED": "1",
    })
    script = r'''
import json, os, sqlite3
path = os.environ["AURA_DB_PATH"]
def counts():
    con = sqlite3.connect(path)
    names = [r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")]
    result = {name: con.execute('SELECT COUNT(*) FROM "' + name + '"').fetchone()[0] for name in names}
    con.close()
    return result
before = counts()
import app
response = app.app.test_client().get('/api/products')
after = counts()
print(json.dumps({"status": response.status_code, "before": before, "after": after}))
'''
    return subprocess.run(
        [sys.executable, "-c", script], cwd=ROOT, env=env,
        capture_output=True, text=True,
    )


def test_app_bootstraps_legacy_head_database_without_losing_existing_rows(tmp_path):
    legacy_db = tmp_path / "legacy-store.db"
    fixture = ROOT / "tests" / "fixtures" / "legacy_schema.sql"
    with sqlite3.connect(legacy_db) as conn:
        conn.executescript(fixture.read_text(encoding="utf-8"))

    with sqlite3.connect(legacy_db) as conn:
        tables = {row[0] for row in conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        )}
        assert "users" not in tables
        assert "customer_order_links" not in tables
        # Keep app startup focused on schema repair; otherwise the normal lazy
        # expiry of aged pending demo orders legitimately adds audit rows.
        if "orders" in tables:
            conn.execute(
                "UPDATE orders SET created_at='2999-01-01 00:00:00' "
                "WHERE status='PENDING_PAYMENT'"
            )
            conn.commit()
        original_counts = {
            table: conn.execute(f'SELECT COUNT(*) FROM "{table}"').fetchone()[0]
            for table in tables if not table.startswith("sqlite_")
        }

    result = _run_app_against_database(legacy_db)
    assert result.returncode == 0, result.stderr
    output = json.loads(result.stdout.strip().splitlines()[-1])
    assert output["status"] == 200
    assert {key: output["after"][key] for key in original_counts} == original_counts
    assert "customer_order_links" in output["after"]


def test_app_bootstraps_an_existing_empty_sqlite_database(tmp_path):
    empty_db = tmp_path / "empty-store.db"
    sqlite3.connect(empty_db).close()

    result = _run_app_against_database(empty_db)
    assert result.returncode == 0, result.stderr
    output = json.loads(result.stdout.strip().splitlines()[-1])
    assert output["status"] == 200
    assert "customer_order_links" in output["after"]


def test_existing_database_is_backed_up_before_migration_and_second_run_is_idempotent(tmp_path):
    db = tmp_path / 'legacy-with-data.db'
    fixture = ROOT / 'tests' / 'fixtures' / 'legacy_schema.sql'
    with sqlite3.connect(db) as conn:
        conn.executescript(fixture.read_text(encoding='utf-8'))
        conn.execute("INSERT INTO categories(name,slug) VALUES('T','t')")
        conn.commit()
    env = os.environ.copy()
    env.update({
        'AURA_DB_PATH': str(db), 'APP_ENV': 'test', 'AURA_SKIP_AUTO_BACKUP': '0',
        'SECRET_KEY': 'schema-test-secret', 'FLASK_SECRET_KEY': 'schema-test-secret',
        'ZALOPAY_KEY1': 'schema-test-key1', 'ZALOPAY_KEY2': 'schema-test-key2',
        'GEMINI_API_KEY': '', 'PYTHON_DOTENV_DISABLED': '1',
    })
    script = "import database.db as d; d.DB_PATH = __import__('os').environ['AURA_DB_PATH']; d.init_db(); d.init_db()"
    for _ in range(2):
        result = subprocess.run([sys.executable, '-c', script], cwd=ROOT, env=env, capture_output=True, text=True)
        assert result.returncode == 0, result.stderr
    backups = list(tmp_path.glob('legacy-with-data.db.bak-*'))
    assert len(backups) == 1
    with sqlite3.connect(db) as conn:
        assert conn.execute('PRAGMA integrity_check').fetchone()[0] == 'ok'
        assert conn.execute('PRAGMA foreign_key_check').fetchall() == []
        assert conn.execute('SELECT COUNT(*) FROM categories WHERE slug="t"').fetchone()[0] == 1


def test_preflight_rejects_duplicate_variants_without_changing_database(tmp_path):
    db = tmp_path / 'duplicate.db'
    with sqlite3.connect(db) as conn:
        conn.executescript((ROOT / 'tests' / 'fixtures' / 'legacy_schema.sql').read_text(encoding='utf-8'))
        conn.execute("INSERT INTO categories(name,slug) VALUES('Category','category')")
        conn.execute("INSERT INTO products(category_id,name,slug,price) VALUES(1,'P','p',10)")
        conn.execute("INSERT INTO product_variants(product_id,sku,color,size) VALUES(1,'A','Black','M')")
        conn.execute("INSERT INTO product_variants(product_id,sku,color,size) VALUES(1,'B','Black','M')")
        conn.commit()
    with sqlite3.connect(db) as conn:
        before = conn.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name='orders'").fetchone()[0]
        before_count = conn.execute('SELECT COUNT(*) FROM product_variants').fetchone()[0]
    env = os.environ.copy()
    env.update({'AURA_DB_PATH': str(db), 'APP_ENV': 'test', 'AURA_SKIP_AUTO_BACKUP': '1',
                'PYTHON_DOTENV_DISABLED': '1'})
    script = "import database.db as d; d.DB_PATH=__import__('os').environ['AURA_DB_PATH']; d.ensure_schema()"
    result = subprocess.run([sys.executable, '-c', script], cwd=ROOT, env=env, capture_output=True, text=True)
    assert result.returncode != 0
    assert 'product_variants có trùng' in result.stderr
    with sqlite3.connect(db) as conn:
        assert conn.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name='orders'").fetchone()[0] == before
        assert conn.execute('SELECT COUNT(*) FROM product_variants').fetchone()[0] == before_count
        assert conn.execute('PRAGMA integrity_check').fetchone()[0] == 'ok'


def test_preflight_rejects_invalid_status_before_schema_changes(tmp_path):
    db = tmp_path / 'invalid-status.db'
    with sqlite3.connect(db) as conn:
        conn.executescript((ROOT / 'tests' / 'fixtures' / 'legacy_schema.sql').read_text(encoding='utf-8'))
        conn.execute("INSERT INTO categories(name,slug) VALUES('C','c')")
        conn.execute("INSERT INTO products(category_id,name,slug,price) VALUES(1,'P','p',10)")
        conn.execute("INSERT INTO orders(order_code,customer_name,customer_phone,customer_address,total_amount,status,payment_method) VALUES('O','N','P','A',10,'BOGUS','COD')")
        conn.commit()
    env = os.environ.copy()
    env.update({'AURA_DB_PATH': str(db), 'APP_ENV': 'test', 'AURA_SKIP_AUTO_BACKUP': '1', 'PYTHON_DOTENV_DISABLED': '1'})
    result = subprocess.run([sys.executable, '-c', "import database.db as d; d.DB_PATH=__import__('os').environ['AURA_DB_PATH']; d.ensure_schema()"], cwd=ROOT, env=env, capture_output=True, text=True)
    assert result.returncode != 0
    assert "orders.id=2 có status='BOGUS'" in result.stderr
    with sqlite3.connect(db) as conn:
        assert conn.execute("SELECT status FROM orders WHERE order_code='O'").fetchone()[0] == 'BOGUS'
        assert conn.execute('PRAGMA integrity_check').fetchone()[0] == 'ok'
