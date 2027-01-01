import sqlite3

import pytest

from pilot.kbot_pilot import create_app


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

    request_human = client.post("/kbot/ask", json={"question": "I want to talk to a human", "business_id": "gym"})
    assert request_human.status_code == 200
    assert request_human.json["handoff"] is True

    inbox = client.get("/kbot/inbox?business_id=gym")
    assert len(inbox.json["items"]) == 1
    assert inbox.json["items"][0]["question"] == "I want to talk to a human"


def test_no_cross_business_answers(app, client):
    add_business(app, "business-a")
    add_business(app, "business-b")
    add_passage(app, "business-a", "Business A offers pottery classes on Saturdays.", "https://a.example/classes")

    response = client.post("/kbot/ask", json={"question": "What pottery classes are offered?", "business_id": "business-b"})

    assert "pottery" not in response.json["answer"].lower()
    assert response.json["source"] is None


def test_inbox_read_returns_only_selected_business(app, client):
    client.post("/kbot/handoff", json={"question": "Please call me", "business_id": "alpha"})
    client.post("/kbot/handoff", json={"question": "Need a person", "business_id": "beta"})

    alpha_inbox = client.get("/kbot/inbox?business_id=alpha")

    assert len(alpha_inbox.json["items"]) == 1
    assert alpha_inbox.json["items"][0]["question"] == "Please call me"


def test_get_refresh_and_ask_json_contract(client):
    refresh = client.get("/kbot/refresh")
    ask = client.post("/kbot/ask", json={"question": "hi"})

    assert refresh.status_code == 200
    assert refresh.json["status"] == "ok"
    assert ask.status_code == 200


def test_demo_page_keeps_external_mount_prefix(app):
    client = app.test_client()
    response = client.get("/", environ_overrides={"SCRIPT_NAME": "/kbot-pilot"})

    assert response.status_code == 200
    assert 'src="/kbot-pilot/kbot/widget.js"' in response.text
    assert 'href="/kbot-pilot/kbot/contact"' in response.text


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
