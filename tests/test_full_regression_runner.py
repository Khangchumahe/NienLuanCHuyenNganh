"""Ensure the consolidated runner does not override the pytest HMAC contract."""
import os
from pathlib import Path

from scripts.run_all_tests import isolated_env


def test_full_regression_environment_uses_pytest_payment_fixtures(tmp_path, monkeypatch):
    for key in ("SECRET_KEY", "ZALOPAY_KEY1", "ZALOPAY_KEY2", "MOMO_SECRET_KEY",
                "GEMINI_API_KEY", "GOOGLE_API_KEY"):
        monkeypatch.setenv(key, "synthetic-inherited-value")
    monkeypatch.setenv("AURA_DB_PATH", "not-the-test-database.sqlite")
    monkeypatch.setenv("APP_ENV", "production")
    env = isolated_env(tmp_path)
    assert env["ZALOPAY_KEY1"] == "pytest-zalopay-key1"
    assert env["ZALOPAY_KEY2"] == "pytest-zalopay-key2"
    assert env["MOMO_SECRET_KEY"] == "pytest-momo-secret"
    assert env["SECRET_KEY"] != "synthetic-inherited-value"
    assert env["APP_ENV"] == "test"
    assert Path(env["AURA_DB_PATH"]).parent == tmp_path
    assert env["CHATBOT_MODE"] == "rules"
    assert env["PYTHON_DOTENV_DISABLED"] == "1"
    assert env["GEMINI_API_KEY"] == env["GOOGLE_API_KEY"] == ""
    assert os.environ["ZALOPAY_KEY2"] == "synthetic-inherited-value"
    assert os.environ["APP_ENV"] == "production"
