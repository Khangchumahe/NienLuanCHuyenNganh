import os
import tempfile
from pathlib import Path

import pytest

_TEST_DB_ROOT = Path(tempfile.mkdtemp(prefix="aura-pytest-")).resolve()
os.environ["APP_ENV"] = "test"
os.environ["AURA_DB_PATH"] = str(_TEST_DB_ROOT / "session.db")
os.environ.setdefault("SECRET_KEY", "pytest-only-secret")
os.environ.setdefault("FLASK_SECRET_KEY", "pytest-only-flask-secret")
os.environ.setdefault("APP_ENV", "test")
os.environ.setdefault("AURA_SKIP_AUTO_BACKUP", "1")
os.environ.setdefault("ALLOW_PAYMENT_SIMULATION", "1")
os.environ.setdefault("FLASK_DEBUG", "0")
os.environ.setdefault("GEMINI_API_KEY", "")
os.environ.setdefault("ZALOPAY_KEY1", "pytest-zalopay-key1")
os.environ.setdefault("ZALOPAY_KEY2", "pytest-zalopay-key2")
os.environ.setdefault("MOMO_SECRET_KEY", "pytest-momo-secret")


@pytest.fixture(autouse=True)
def isolated_sqlite_database(tmp_path, monkeypatch):
    from database import db

    monkeypatch.setattr(db, "DB_PATH", str(tmp_path / "store.db"))
    db.init_db()
    yield


def pytest_sessionstart(session):
    """Fail closed before tests can import app/database with the default DB."""
    configured = Path(os.environ["AURA_DB_PATH"]).resolve()
    real_db = (Path(__file__).resolve().parents[1] / "database" / "store.db").resolve()
    if configured == real_db:
        raise RuntimeError("pytest từ chối dùng database/store.db; cần DB tạm.")
