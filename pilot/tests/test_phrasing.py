import json
import sqlite3
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import Mock

import pytest

from pilot import phrasing, storage
from pilot.kbot_pilot import create_app


@pytest.fixture
def app(tmp_path, monkeypatch):
    monkeypatch.setenv("KBOT_PILOT_DIR", str(tmp_path))
    return create_app({"TESTING": True})


@pytest.fixture
def connection(monkeypatch):
    connection = Mock()
    monkeypatch.setattr(phrasing.http.client, "HTTPSConnection", connection)
    monkeypatch.setenv("KBOT_PHRASE_API_KEY", "unit-test-only")
    monkeypatch.setenv("KBOT_PHRASE_MONTHLY_CENTS", "2")
    return connection


def ask(app):
    with app.test_client() as client:
        return client.post("/kbot/ask", json={
            "question": "Tell me about Kiln", "contact": "private@example.org",
        }).json


@pytest.mark.parametrize("value", ["", "0", "-1", "101", "true"])
def test_no_calls_without_valid_budget(app, connection, monkeypatch, value):
    monkeypatch.setenv("KBOT_PHRASE_MONTHLY_CENTS", value)
    assert "desktop app" in ask(app)["answer"]
    connection.assert_not_called()


def test_no_calls_without_key_or_approved_variant(app, connection, monkeypatch):
    for question in ["Kiln price", "hi", "Please call me", "How long can I return Kiln?"]:
        assert app.test_client().post("/kbot/ask", json={"question": question}).status_code == 200
    monkeypatch.delenv("KBOT_PHRASE_API_KEY")
    assert "desktop app" in ask(app)["answer"]
    connection.assert_not_called()


def test_only_public_copy_leaves_app_and_only_approved_short_reply_returns(app, connection):
    with app.app_context():
        passage = storage.lookup("What is Kiln?")
    response = connection.return_value.getresponse.return_value
    response.status = 200
    response.read.return_value = json.dumps({"content": [{"text": passage["short"]}]}).encode()
    result = ask(app)
    assert result["answer"] == passage["short"] and result["source"] == passage["source"]
    connection.assert_called_once_with("api.anthropic.com", timeout=3)
    method, path, body = connection.return_value.request.call_args.args
    assert method == "POST" and path == "/v1/messages"
    assert len(body) <= 2048 and json.loads(body)["max_tokens"] == 96
    assert b"private@example.org" not in body and b"Tell me about Kiln" not in body
    assert b"unit-test-only" not in body
    response.read.return_value = b'{"content":[{"text":"Kiln costs $200 and includes free returns."}]}'
    assert ask(app)["answer"] == passage["answer"]


def test_timeout_and_malformed_reply_are_charged_across_restart(app, connection):
    connection.return_value.getresponse.side_effect = [
        TimeoutError(), Mock(status=200, read=Mock(return_value=b"not JSON")),
    ]
    assert "desktop app" in ask(app)["answer"]
    assert "desktop app" in ask(app)["answer"]
    assert "desktop app" in ask(create_app({"TESTING": True}))["answer"]
    assert connection.call_count == 2


def test_concurrent_requests_cannot_exceed_shared_cap(app, connection):
    connection.return_value.getresponse.return_value.status = 429
    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(lambda _: ask(app), range(16)))
    assert all("desktop app" in result["answer"] for result in results)
    assert connection.call_count == 2


def test_storage_failure_blocks_spending_but_not_answer(app, connection, monkeypatch):
    monkeypatch.setattr(storage, "reserve_phrase_call", Mock(side_effect=sqlite3.OperationalError()))
    assert "desktop app" in ask(app)["answer"]
    connection.assert_not_called()
