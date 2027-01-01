import json
from pathlib import Path
from uuid import uuid4

import pytest

from pilot.kbot_pilot import create_app
from pilot.seed_demo import main as seed_demo


@pytest.fixture
def app(tmp_path, monkeypatch):
    monkeypatch.setenv("KBOT_PILOT_DIR", str(tmp_path))
    return create_app({"TESTING": True})


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def gym(tmp_path, app):
    # A second mount deliberately shares the test DB, but not the business.
    path = tmp_path / "gym.json"
    path.write_text(json.dumps({
        "business_id": "gym", "name": "Gym", "revision": "test",
        "page": "https://gym.example/pricing", "contact": "#contact",
        "facts": [{
            "section": "", "questions": ["What is the monthly membership cost?"],
            "excerpt": "Monthly membership: $25", "answer": "Monthly membership costs $25 per month.",
        }],
    }), encoding="utf-8")
    return create_app({"TESTING": True, "BUSINESS_ID": "gym", "APPROVED_FILE": path})


def test_verified_answer_includes_source_link(gym):
    response = gym.test_client().post("/kbot/ask", json={
        "question": "What is the monthly membership cost?", "business_id": "gym",
    })

    assert response.status_code == 200
    assert response.json["answer"] == "Monthly membership costs $25 per month."
    assert response.json["source"] == "https://gym.example/pricing"


@pytest.mark.parametrize("question", [
    "Do you offer helicopter lessons?", "What is the refund policy for Kiln?",
    "How much is Kiln in 2030?", "Do you have human agents?", "I do not want to talk to a human",
    "I don't need a human", "Is there a manager discount?", "What are your support hours?",
    "Someone?", "Are you a human?", "A manager", "Never call me",
])
def test_missing_evidence_offers_contact(client, question):
    response = client.post("/kbot/ask", json={"question": question})

    assert response.status_code == 200
    assert "contact the business" in response.json["answer"].lower()
    assert response.json["contact_url"] == "https://zotiak.ai/#about"
    assert response.json["source"] is None
    assert response.json["handoff"] is False
    assert not client.get("/kbot/inbox").json["items"]


@pytest.mark.parametrize("text", ["hi", "Hi there!", "hello", "Hey KBot", "good morning"])
def test_greeting_does_not_queue(client, text):
    greeting = client.post("/kbot/ask", json={"question": text})
    assert greeting.status_code == 200
    assert greeting.json["answer"].startswith("Hi!")
    assert greeting.json["handoff"] is False
    assert client.post("/kbot/handoff", json={"question": text}).status_code == 400
    assert not client.get("/kbot/inbox").json["items"]


@pytest.mark.parametrize("question", [
    "I want to talk to a human", "Can I speak to a human?", "Human please!",
    "I need a person", "Please connect me with an agent", "I’d like to speak with a real person",
    "Can I talk to someone?", "Could you please connect me to a real human?",
])
def test_explicit_human_request_queues_handoff(client, question):
    request_human = client.post("/kbot/ask", json={"question": question, "contact": "test@example.com"})
    assert request_human.status_code == 200
    assert request_human.json["handoff"] is True

    inbox = client.get("/kbot/inbox")
    assert len(inbox.json["items"]) == 1
    assert inbox.json["items"][0]["question"] == question
    assert inbox.json["items"][0]["contact"] == "test@example.com"
    assert inbox.json["items"][0]["id"] == request_human.json["handoff_id"]


def test_no_cross_business_answers(client, gym):
    for caller, query, foreign_id in [
        (client, "What is the monthly membership cost?", "gym"),
        (gym.test_client(), "How much is Kiln?", "zotiak"),
    ]:
        assert caller.post("/kbot/ask", json={"question": query}).json["source"] is None
        assert caller.post("/kbot/ask", json={"question": query, "business_id": foreign_id}).status_code == 404
        assert caller.post("/kbot/handoff", json={"question": "Call me", "business_id": foreign_id}).status_code == 404
        assert caller.get("/kbot/inbox", query_string={"business_id": foreign_id}).status_code == 404


def test_inbox_read_returns_only_selected_business(client, gym, tmp_path):
    assert client.post("/kbot/handoff", json={"question": "Please call me", "contact": "test@example.com"}).status_code == 201
    assert gym.test_client().post("/kbot/handoff", json={"question": "Need a person"}).status_code == 201
    reopened = create_app({"TESTING": True}).test_client()
    inbox = reopened.get("/kbot/inbox")
    assert inbox.cache_control.no_store
    assert [item["question"] for item in inbox.json["items"]] == ["Please call me"]
    assert inbox.json["items"][0]["contact"] == "test@example.com"
    assert list(tmp_path.glob("*.sqlite3")) == [tmp_path / "inbox.sqlite3"]


def test_retry_does_not_duplicate_or_rewrite_request(client):
    payload = {"question": "I need a human", "request_id": str(uuid4())}
    assert client.post("/kbot/ask", json=payload).json["queued"]
    assert client.post("/kbot/ask", json=payload).json["queued"]
    assert client.post("/kbot/ask", json=payload | {"question": "Call me"}).status_code == 409
    assert len(client.get("/kbot/inbox").json["items"]) == 1


def test_non_test_address_never_queued(client):
    assert client.post("/kbot/handoff", json={"question": "Call me", "email": "someone@zotiak.ai"}).status_code == 400
    assert client.post("/kbot/ask", json={"question": "Call me", "contact": "", "email": "a@zotiak.ai"}).status_code == 400
    assert client.post("/kbot/ask", json={"question": "Human please someone@zotiak.ai"}).status_code == 400
    assert client.get("/kbot/inbox").json["items"] == []


def test_handoff_contact_is_optional_and_validation_is_safe(client):
    assert client.post("/kbot/handoff", json={"question": "Need a person"}).status_code == 201
    assert client.get("/kbot/inbox").json["items"][0]["contact"] == ""
    for contact in (["bad"], "real@zotiak.ai", "test@example.com.org", "a" * 201 + "@example.com"):
        payload = {"question": "Need a person", "contact": contact}
        assert client.post("/kbot/handoff", json=payload).status_code == 400
    assert len(client.get("/kbot/inbox").json["items"]) == 1


def test_demo_seed_is_idempotent_and_serves_approved_answers(app, client):
    seed_demo()
    seed_demo()
    count = client.get("/kbot/refresh")
    answer = client.post("/kbot/ask", json={"question": "What does Zotiak do?"})
    assert count.json["indexed_passages"] == len(json.loads(
        app.config["APPROVED_FILE"].read_text(encoding="utf-8")
    )["facts"])
    assert answer.json["source"] == "https://zotiak.ai/#kiln"
    assert "zotiak" in answer.json["answer"].lower()


def test_refresh_rebuilds_index_and_preserves_last_good_answers(gym):
    client = gym.test_client()
    question = {"question": "What is the monthly membership cost?"}
    source = Path(gym.config["APPROVED_FILE"])
    source.write_text(source.read_text().replace("$25", "$26"))
    assert "$25" in client.post("/kbot/ask", json=question).json["answer"]
    assert client.get("/kbot/refresh").json["indexed_passages"] == 1
    assert "$26" in client.post("/kbot/ask", json=question).json["answer"]
    snapshot = json.loads(source.read_text())
    snapshot["facts"] *= 2  # Duplicate unique key after DELETE: transaction must roll back.
    source.write_text(json.dumps(snapshot))
    assert client.get("/kbot/refresh").status_code == 503
    assert "$26" in client.post("/kbot/ask", json=question).json["answer"]


def test_verified_pilot_prices(client):
    for query, price in [("Kiln price", "$5"), ("How much are packs?", "$19–$39")]:
        result = client.post("/kbot/ask", json={"question": query}).json
        assert price in result["answer"] and result["source"].startswith("https://zotiak.ai/")


def test_get_refresh_and_ask_json_contract(client):
    refresh = client.get("/kbot/refresh")
    ask = client.post("/kbot/ask", json={"question": "hi"})

    assert refresh.status_code == 200
    assert refresh.json["status"] == "ok"
    assert "checked_at" in refresh.json
    assert "refreshed_at" not in refresh.json
    assert ask.status_code == 200


def test_demo_page_keeps_external_mount_prefix(app):
    client = app.test_client()
    response = client.get("/", environ_overrides={"SCRIPT_NAME": "/kbot-pilot"})

    assert response.status_code == 200
    assert 'src="/kbot-pilot/kbot/widget.js"' in response.text
    assert 'href="/kbot-pilot/kbot/contact"' in response.text
    assert "Refresh is manual" in response.text
    assert "no website crawl or automatic refresh" in response.text
    assert "Phrase generation is not implemented" in response.text


def test_ask_requires_question_string(client):
    assert client.post("/kbot/ask", json={}).status_code == 400
    assert client.post("/kbot/ask", json={"question": 3}).status_code == 400


def test_widget_uses_mounted_assets_and_actions(client):
    mount = {"SCRIPT_NAME": "/kbot-pilot"}
    panel = client.get("/kbot/assets/?business_id=zotiak", environ_overrides=mount)
    assert panel.status_code == 200
    for asset in ["panel.js", "panel.css"]:
        assert f'"/kbot-pilot/kbot/assets/{asset}"' in panel.text
        assert client.get("/kbot/assets/" + asset).status_code == 200
    for route in ["ask", "handoff"]:
        assert f'action="/kbot-pilot/kbot/{route}"' in panel.text
    assert client.get("/kbot/widget.js").mimetype == "application/javascript"
    assert client.get("/kbot/assets/?business_id=gym").status_code == 404
    assert client.get("/kbot/contact", headers={"Accept": "text/html"}).location == "https://zotiak.ai/#about"


def test_testers_can_view_queued_request_in_browser(client):
    payload = {"question": "Contact me please", "contact": "alex@example.org"}
    saved = client.post("/kbot/handoff", json=payload)
    inbox = client.get("/kbot/inbox", headers={"Accept": "text/html"},
                       environ_overrides={"SCRIPT_NAME": "/kbot-pilot"})
    assert inbox.cache_control.no_store and "Accept" in inbox.vary
    assert 'href="/kbot-pilot/"' in inbox.text
    assert saved.json["handoff_id"] in inbox.text
    assert payload["question"] in inbox.text and payload["contact"] in inbox.text


def test_unavailable_database_never_confirms_a_save(app, client, tmp_path):
    app.config["INBOX_DB"] = tmp_path / "missing" / "inbox.sqlite3"
    response = client.post("/kbot/handoff", json={"question": "Please call me"})
    assert response.status_code == 503 and "queued" not in response.json
    assert "https://zotiak.ai/#about" in client.get("/kbot/assets/").text


def test_pilot_routes_match_server_contract(app):
    rules = {(rule.rule, tuple(sorted(rule.methods - {"HEAD", "OPTIONS"}))) for rule in app.url_map.iter_rules()}
    assert ("/", ("GET",)) in rules
    assert ("/kbot/refresh", ("GET",)) in rules
    assert ("/kbot/ask", ("POST",)) in rules
    assert ("/kbot/handoff", ("POST",)) in rules
    assert ("/kbot/inbox", ("GET",)) in rules
