from types import SimpleNamespace
from unittest.mock import Mock

import pytest


def _engine(monkeypatch, side_effect):
    from services.agentic_rag import AgenticRAGEngine

    engine = AgenticRAGEngine()
    engine.client = SimpleNamespace(models=SimpleNamespace(generate_content=Mock(side_effect=side_effect)))
    monkeypatch.setenv('CHATBOT_RETRY_ATTEMPTS', '2')
    monkeypatch.setenv('CHATBOT_CIRCUIT_FAILURES', '10')
    waits = []
    monkeypatch.setattr('services.agentic_rag.time.sleep', waits.append)
    monkeypatch.setattr('services.agentic_rag.random.uniform', lambda low, high: 0.0)
    return engine, waits


def test_gemini_retry_temporary_failure_then_success_uses_backoff(monkeypatch):
    from services.agentic_rag import set_retry_budget_callback, reset_retry_budget_callback

    class ServerError(Exception):
        code = 503

    response = object()
    engine, waits = _engine(monkeypatch, [ServerError('temporary'), response])
    token = set_retry_budget_callback(lambda: True)
    try:
        assert engine._generate_content_with_retry(model='test') is response
    finally:
        reset_retry_budget_callback(token)
    assert engine.client.models.generate_content.call_count == 2
    assert waits == [0.25]
    assert engine._gemini_failure_count == 0


def test_gemini_retry_exhaustion_counts_each_temporary_failure(monkeypatch):
    from services.agentic_rag import set_retry_budget_callback, reset_retry_budget_callback

    class ServerError(Exception):
        code = 503

    engine, waits = _engine(monkeypatch, ServerError('temporary'))
    token = set_retry_budget_callback(lambda: True)
    try:
        with pytest.raises(ServerError):
            engine._generate_content_with_retry(model='test')
    finally:
        reset_retry_budget_callback(token)
    assert engine.client.models.generate_content.call_count == 3
    assert engine._gemini_failure_count == 3
    assert waits == [0.25, 0.5]


def test_gemini_does_not_retry_other_4xx(monkeypatch):
    from services.agentic_rag import set_retry_budget_callback, reset_retry_budget_callback

    class BadRequest(Exception):
        code = 400

    engine, waits = _engine(monkeypatch, BadRequest('invalid request'))
    token = set_retry_budget_callback(lambda: pytest.fail('400 must not request retry budget'))
    try:
        with pytest.raises(BadRequest):
            engine._generate_content_with_retry(model='test')
    finally:
        reset_retry_budget_callback(token)
    assert engine.client.models.generate_content.call_count == 1
    assert waits == []


def test_gemini_retry_is_denied_when_atomic_quota_is_exhausted(monkeypatch):
    from database.db import get_db_connection
    from services.chatbot_guardrails import reserve_request
    from services.agentic_rag import set_retry_budget_callback, reset_retry_budget_callback

    class ServerError(Exception):
        code = 503

    monkeypatch.setenv('CHATBOT_DAILY_CALL_LIMIT', '2')
    monkeypatch.setenv('CHATBOT_USER_DAILY_LIMIT', '2')
    engine, waits = _engine(monkeypatch, ServerError('temporary'))
    assert reserve_request('user', 'retry-budget-user', call_count=2)
    token = set_retry_budget_callback(lambda: reserve_request('user', 'retry-budget-user', call_count=1))
    try:
        with pytest.raises(ServerError):
            engine._generate_content_with_retry(model='test')
    finally:
        reset_retry_budget_callback(token)
    conn = get_db_connection()
    try:
        assert conn.execute('SELECT calls FROM llm_usage WHERE identity_hash=?',
                            (__import__('hashlib').sha256(b'retry-budget-user').hexdigest(),)).fetchone()[0] == 2
    finally:
        conn.close()
    assert engine.client.models.generate_content.call_count == 1
    assert waits == []
