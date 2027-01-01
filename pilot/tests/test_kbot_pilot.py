import sqlite3

import pytest

from pilot.kbot_pilot import create_app
from pilot.seed_demo import DEMO_PASSAGES, seed_demo


@pytest.fixture
def app(tmp_path):
    return create_app({
        "TESTING": True,
        "KBOT_DB": str(tmp_path / "kbot.sqlite3"),
        "INBOX_DB": str(tmp_path / "inbox.sqlite3"),
        "MIN_MATCH_SCORE": 0.5,
    })


@pytest.fixture
def client(app):
    return app.test_client()


def add_business(app, business_id, contact_url="https://example.com/contact"):
    with sqlite3.connect(app.config["KBOT_DB"]) as conn:
        conn.execute("INSERT INTO businesses (business_id, contact_url) VALUES (?, ?)", (business_id, contact_url))


def add_passage(app, business_id, content, source_url):
    with sqlite3.connect(app.config["KBOT_DB"]) as conn:
        conn.execute(
            "INSERT INTO passages (id, business_id, content, source_url) VALUES (?, ?, ?, ?)",
            (f"passage-{business_id}", business_id, content, source_url),
        )


def test_verified_answer_includes_source_link(app, client):
    add_business(app, "gym")
    add_passage(app, "gym", "Monthly membership costs $25 per month.", "https://gym.example/pricing")

    response = client.post("/kbot/ask", json={"question": "What is the monthly membership cost?", "business_id": "gym"})

    assert response.status_code == 200
    assert response.json["answer"] == "Monthly membership costs $25 per month."
    assert response.json["source"] == "https://gym.example/pricing"


def test_missing_evidence_offers_contact(app, client):
    add_business(app, "shop", "https://shop.example/contact")

    response = client.post("/kbot/ask", json={"question": "Do you offer helicopter lessons?", "business_id": "shop"})

    assert response.status_code == 200
    assert "contact the business" in response.json["answer"].lower()
    assert response.json["contact_url"] == "https://shop.example/contact"
    assert response.json["source"] is None


def test_explicit_human_request_queues_handoff_but_greeting_does_not(app, client):
    greeting = client.post("/kbot/ask", json={"question": "hi"})
    assert greeting.status_code == 200
    assert greeting.json["handoff"] is False

    request_human = client.post("/kbot/ask", json={
        "question": "I want to talk to a human",
        "contact": "test@example.com",
        "business_id": "gym",
    })
    assert request_human.status_code == 200
    assert request_human.json["handoff"] is True

    inbox = client.get("/kbot/inbox?business_id=gym")
    assert len(inbox.json["items"]) == 1
    assert inbox.json["items"][0]["question"] == "I want to talk to a human"
    assert inbox.json["items"][0]["contact"] == "test@example.com"


def test_no_cross_business_answers(app, client):
    add_business(app, "business-a")
    add_business(app, "business-b")
    add_passage(app, "business-a", "Business A offers pottery classes on Saturdays.", "https://a.example/classes")

    response = client.post("/kbot/ask", json={"question": "What pottery classes are offered?", "business_id": "business-b"})

    assert "pottery" not in response.json["answer"].lower()
    assert response.json["source"] is None


def test_inbox_read_returns_only_selected_business(app, client):
    client.post("/kbot/handoff", json={"question": "Please call me", "contact": "test@example.com", "business_id": "alpha"})
    client.post("/kbot/handoff", json={"question": "Need a person", "business_id": "beta"})

    alpha_inbox = client.get("/kbot/inbox?business_id=alpha")

    assert len(alpha_inbox.json["items"]) == 1
    assert alpha_inbox.json["items"][0]["question"] == "Please call me"
    assert alpha_inbox.json["items"][0]["contact"] == "test@example.com"


def test_handoff_contact_is_optional_and_validation_is_safe(client):
    no_contact = client.post("/kbot/handoff", json={"question": "Need a person"})
    assert no_contact.status_code == 201
    assert client.get("/kbot/inbox").json["items"][0]["contact"] == ""

    bad_contact = client.post("/kbot/handoff", json={"question": "Need a person", "contact": ["bad"]})
    assert bad_contact.status_code == 400


def test_demo_seed_is_idempotent_and_serves_approved_answers(app, client):
    seed_demo(app.config["KBOT_DB"])
    seed_demo(app.config["KBOT_DB"])

    count = client.get("/kbot/refresh")
    answer = client.post("/kbot/ask", json={"question": "What does Zotiak do?"})

    assert count.json["indexed_passages"] == len(DEMO_PASSAGES)
    assert answer.json["source"] == "https://zotiak.ai/"
    assert "zotiak" in answer.json["answer"].lower()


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


def test_pilot_routes_match_server_contract(app):
    rules = {(rule.rule, tuple(sorted(rule.methods - {"HEAD", "OPTIONS"}))) for rule in app.url_map.iter_rules()}
    assert ("/", ("GET",)) in rules
    assert ("/kbot/refresh", ("GET",)) in rules
    assert ("/kbot/ask", ("POST",)) in rules
    assert ("/kbot/handoff", ("POST",)) in rules
    assert ("/kbot/inbox", ("GET",)) in rules
