import os
import socket
from unittest.mock import Mock

import httpx
import pytest
from dotenv import load_dotenv
from google import genai


def test_default_test_environment_uses_rules_without_provider_credentials(monkeypatch):
    from services.agentic_rag import AgenticRAGEngine

    for name in ("GEMINI_API_KEY", "GOOGLE_API_KEY", "CHATBOT_TIMEOUT_MS", "AURA_LLM_DEBUG"):
        assert name not in os.environ
    assert os.environ["CHATBOT_MODE"] == "rules"
    create_client = Mock(side_effect=AssertionError("Không được khởi tạo client trong test rules."))
    monkeypatch.setattr(genai, "Client", create_client)
    assert AgenticRAGEngine().client is None
    create_client.assert_not_called()
    assert os.environ["PYTHON_DOTENV_DISABLED"] == "1"
    assert not load_dotenv(stream=_BlockedDotenvStream())


class _BlockedDotenvStream:
    def read(self, *args):
        pytest.fail("Pytest không được đọc luồng dotenv.")


def test_mock_credentials_cannot_create_real_gemini_client(monkeypatch):
    from services.agentic_rag import AgenticRAGEngine

    monkeypatch.setenv("GEMINI_API_KEY", "pytest-placeholder-gemini")
    monkeypatch.setenv("GOOGLE_API_KEY", "pytest-placeholder-google")
    monkeypatch.setenv("CHATBOT_TIMEOUT_MS", "15000")
    monkeypatch.setenv("AURA_LLM_DEBUG", "1")
    with pytest.raises(pytest.fail.Exception, match="chặn khởi tạo Gemini SDK"):
        AgenticRAGEngine()


@pytest.mark.llm_mocked
def test_mock_marker_still_blocks_unmocked_network():
    with genai.Client(api_key="pytest-placeholder-gemini", vertexai=False) as client:
        with pytest.raises(pytest.fail.Exception, match="chặn request mạng"):
            client.models.generate_content(model="fixture-model", contents="fixture")
    with httpx.Client() as client, pytest.raises(pytest.fail.Exception, match="chặn request mạng"):
        client.get("https://fixture.invalid")


def test_llm_network_guard_blocks_dns_and_direct_socket_connection():
    with pytest.raises(pytest.fail.Exception, match="chặn request mạng"):
        socket.getaddrinfo("fixture.invalid", 443)
    with socket.socket() as connection, pytest.raises(pytest.fail.Exception, match="chặn request mạng"):
        connection.connect(("192.0.2.1", 443))
