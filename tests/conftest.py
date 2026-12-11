import os
import socket
import tempfile
from contextvars import ContextVar
from pathlib import Path

import pytest

_LLM_ENV = ("GEMINI_API_KEY", "GOOGLE_API_KEY", "CHATBOT_TIMEOUT_MS", "AURA_LLM_DEBUG", "AURA_EMBEDDING_MODEL", "AURA_OLLAMA_URL")
_llm_mocked = ContextVar("pytest_llm_mocked", default=False)
_sdk_guards = pytest.MonkeyPatch()

_TEST_DB_ROOT = Path(tempfile.mkdtemp(prefix="aura-pytest-")).resolve()
os.environ["APP_ENV"] = "test"
os.environ["AURA_DB_PATH"] = str(_TEST_DB_ROOT / "session.db")
os.environ["PYTHON_DOTENV_DISABLED"] = "1"
os.environ["CHATBOT_MODE"] = "rules"
for name in _LLM_ENV:
    os.environ.pop(name, None)
os.environ.setdefault("SECRET_KEY", "pytest-only-secret")
os.environ.setdefault("FLASK_SECRET_KEY", "pytest-only-flask-secret")
os.environ.setdefault("APP_ENV", "test")
os.environ.setdefault("AURA_SKIP_AUTO_BACKUP", "1")
os.environ.setdefault("ALLOW_PAYMENT_SIMULATION", "1")
os.environ.setdefault("FLASK_DEBUG", "0")
os.environ.setdefault("ZALOPAY_KEY1", "pytest-zalopay-key1")
os.environ.setdefault("ZALOPAY_KEY2", "pytest-zalopay-key2")
os.environ.setdefault("MOMO_SECRET_KEY", "pytest-momo-secret")


@pytest.fixture(autouse=True)
def isolate_llm_environment(request, monkeypatch):
    for name in _LLM_ENV:
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("PYTHON_DOTENV_DISABLED", "1")
    monkeypatch.setenv("CHATBOT_MODE", "rules")
    token = _llm_mocked.set(request.node.get_closest_marker("llm_mocked") is not None)
    try:
        yield
    finally:
        _llm_mocked.reset(token)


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

    import httpx
    from google.genai._api_client import BaseApiClient

    original_init = BaseApiClient.__init__

    def guarded_init(self, *args, **kwargs):
        if not _llm_mocked.get():
            pytest.fail("Pytest chặn khởi tạo Gemini SDK. Dùng mock hoặc marker llm_mocked với transport giả.", pytrace=False)
        return original_init(self, *args, **kwargs)

    def deny_network(*args, **kwargs):
        pytest.fail("Pytest chặn request mạng của LLM/HTTP SDK. Cần mock transport, kể cả khi dùng llm_mocked.", pytrace=False)

    _sdk_guards.setattr(BaseApiClient, "__init__", guarded_init)
    _sdk_guards.setattr(BaseApiClient, "_request_once", deny_network)
    _sdk_guards.setattr(BaseApiClient, "_async_request_once", deny_network)
    _sdk_guards.setattr(httpx.HTTPTransport, "handle_request", deny_network)
    _sdk_guards.setattr(httpx.AsyncHTTPTransport, "handle_async_request", deny_network)
    _sdk_guards.setattr(socket, "getaddrinfo", deny_network)
    _sdk_guards.setattr(socket.socket, "connect", deny_network)
    _sdk_guards.setattr(socket.socket, "connect_ex", deny_network)
    # gRPC transports can open their own sockets outside Python's socket API.
    try:
        import grpc
    except ImportError:
        return
    for transport in (grpc, grpc.aio):
        _sdk_guards.setattr(transport, "secure_channel", deny_network)
        _sdk_guards.setattr(transport, "insecure_channel", deny_network)


def pytest_sessionfinish(session, exitstatus):
    _sdk_guards.undo()
