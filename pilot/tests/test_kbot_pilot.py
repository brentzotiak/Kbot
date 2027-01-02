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
    "Someone?", "A manager", "Never call me",
    "Is Kiln available for Mac?", "What OS does Kiln run on?", "Does Kiln work on Windows?",
    "Are you ChatGPT?", "What model are you?", "Who made you?", "How much?", "What is the price?",
    # Retest 630, guards 8–10: unapproved tier, combined price, and missing context.
    "what does the $2500 option include",
    "how much is kiln and the packs",
    "and the packs?",
    # Pass 3–4: trial, follow-up without history, mac, multi-part compounds.
    "is there a way to try kiln before i buy?",
    "and how do I get it?",
    "and the model packs?",
    "what about offline?",
    "do you have a mac version?",
    "how much are the packs and can I buy them separately?",
    "does kiln work offline and how much are the packs?",
    "how much is kiln and does it work on mac?",
    "Kiln vs ChatGPT - what's the difference?",
])
def test_missing_evidence_offers_contact(client, question):
    response = client.post("/kbot/ask", json={"question": question})

    assert response.status_code == 200
    assert "contact the business" in response.json["answer"].lower()
    assert response.json["contact_url"] == "https://zotiak.ai/#about"
    assert response.json["source"] is None
    assert response.json["handoff"] is False
    assert not client.get("/kbot/inbox").json["items"]


@pytest.mark.parametrize("text", [
    "hi", "Hi there!", "hello", "Hey KBot", "good morning",
    "hi, is anyone there?", "is anyone there", "HELLO! Is anybody there?",
    "Hey, anyone there?", "Hi there, is anyone out there?", "Anybody there?",
    "is someone there?", "anyone around?", "hey, is someone there?", "hello, anyone around?",
])
def test_greeting_does_not_queue(client, text):
    for contact in ({}, {"contact": "alex@example.org"}):
        greeting = client.post("/kbot/ask", json={"question": text, **contact})
        assert greeting.status_code == 200
        assert greeting.json["answer"].startswith("Hi!")
        assert greeting.json["greeting"] is True and greeting.json["handoff"] is False
    assert client.post("/kbot/handoff", json={"question": text}).status_code == 400
    assert not client.get("/kbot/inbox").json["items"]


@pytest.mark.parametrize("question", [
    "hey, is this a real person?", "am I talking to a bot or a real person?",
    "hi, is anyone there to help with a refund?",
])
def test_unanswered_questions_are_not_swallowed_as_greetings(client, question):
    fallback = client.post("/kbot/ask", json={"question": question}).json
    assert fallback["contact_url"] == "https://zotiak.ai/#about" and not fallback["handoff"]
    reply = client.post("/kbot/ask", json={"question": question, "contact": "alex@example.org"})
    assert reply.json["queued"] is True
    item, = client.get("/kbot/inbox").json["items"]
    assert item["question"] == question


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


@pytest.mark.parametrize("question", [
    "I need to speak with a real person about Kiln pricing",
    "I want to speak with a real person about a refund",
    "Could you connect me with an agent regarding the Windows build?",
    "Can I talk to someone about my order, please?",
])
def test_handoff_keeps_the_complete_request_and_topic(client, question):
    response = client.post("/kbot/handoff", json={"question": question})
    assert response.status_code == 201 and response.json["queued"]
    item, = client.get("/kbot/inbox").json["items"]
    assert item["question"] == question
    assert item["id"] == response.json["handoff_id"]


@pytest.mark.parametrize("question", [
    "hi", "Is this a bot?", "How much is Kiln?", "Is this a real person?",
    "Do I need to speak with a real person about a refund?",
    "I don't want to speak with a real person about Kiln pricing",
    "What does a real person know about Kiln?", "I need a person or is this enough?",
])
def test_handoff_requires_a_request_even_with_contact(client, question):
    response = client.post("/kbot/handoff", json={"question": question, "contact": "alex@example.org"})
    assert response.status_code == 400
    assert not client.get("/kbot/inbox").json["items"]


def test_unanswered_question_with_contact_queues_once_across_retries(client):
    payload = {"question": "Can I get a refund?", "contact": "alex@example.org", "request_id": str(uuid4())}
    response = client.post("/kbot/ask", json=payload)
    assert response.status_code == 200 and response.json["handoff"] and response.json["queued"]
    assert response.json["handoff_id"] == payload["request_id"]
    retry = client.post("/kbot/ask", json=payload)
    assert retry.json == response.json
    for change in [{"question": "What are your hours?"}, {"contact": "pat@example.net"}]:
        assert client.post("/kbot/ask", json=payload | change).status_code == 409
    item, = client.get("/kbot/inbox").json["items"]
    assert item["question"] == payload["question"] and item["contact"] == payload["contact"]


def test_unanswered_question_still_requires_valid_contact_and_site(client):
    payload = {"question": "Can I get a refund?", "contact": "  "}
    fallback = client.post("/kbot/ask", json=payload)
    assert not fallback.json["handoff"] and fallback.json["contact_url"] == "https://zotiak.ai/#about"
    assert client.post("/kbot/ask", json=payload | {"contact": "someone@zotiak.ai"}).status_code == 400
    assert client.post("/kbot/ask", json=payload | {
        "contact": "alex@example.org", "business_id": "gym",
    }).status_code == 404
    assert not client.get("/kbot/inbox").json["items"]


@pytest.mark.parametrize("question", ["hi", "How much is Kiln?", "What can you do?", "What is Kiln exactly?"])
def test_contact_does_not_escalate_greeting_or_known_answer(client, question):
    response = client.post("/kbot/ask", json={"question": question, "contact": "alex@example.org"})
    assert response.json.get("greeting") or response.json["source"]
    assert not response.json["handoff"]
    assert not client.get("/kbot/inbox").json["items"]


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


@pytest.mark.parametrize("path, payload, status", [
    ("/kbot/handoff", {"question": "Please call me"}, 201),
    ("/kbot/ask", {"question": "Please call me"}, 200),
    ("/kbot/ask", {"question": "Can I get a refund?", "contact": "alex@example.org"}, 200),
])
def test_queued_requests_require_uuid_only_when_supplied(client, path, payload, status):
    invalid = client.post(path, json=payload | {"request_id": "curl-123"})
    assert invalid.status_code == 400 and invalid.json["error"] == "Invalid request ID."
    assert not client.get("/kbot/inbox").json["items"]

    saved = client.post(path, json=payload)
    assert saved.status_code == status
    retry = client.post(path, json=payload | {"request_id": saved.json["handoff_id"]})
    assert retry.status_code == status and retry.json == saved.json
    assert len(client.get("/kbot/inbox").json["items"]) == 1


def test_non_queuing_ask_ignores_request_id(client):
    reply = client.post("/kbot/ask", json={"question": "Kiln price", "request_id": "curl-123"})
    assert reply.status_code == 200 and reply.json["source"]
    assert not client.get("/kbot/inbox").json["items"]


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


@pytest.mark.parametrize("question, canonical", [
    ("is kiln out yet?", "How do I get Kiln?"),
    ("do the packs need internet", "Does Kiln work offline?"),
    ("is my data sent anywhere", "Does anything leave my machine?"),
    ("what's included in the $5", "How much is Kiln?"),
    ("is it $5 a month", "How much is Kiln?"),
    ("how much is the task automation model", "Custom LLM for task automation"),
    ("tell me more about the custom model for invoices", "How much is a custom model?"),
    # Pass 3, room 672: replay the exact wording, including typos.
    ("how much are the packs", "How much are packs?"),
    ("how much r the packs", "How much are packs?"),
    ("do u have modle packs", "What are Kiln packs?"),
    ("is kiln ofline?", "Is Kiln offline?"),
    ("does it need internet?", "Does Kiln need internet?"),
    ("wat is kiln", "What is Kiln?"),
    ("how mutch is kiln", "How much is Kiln?"),
    ("what was the price again?", "How much is Kiln?"),
    # Pass 4, room 706: exact visitor wording.
    ("how much is the kiln app?", "How much is Kiln?"),
    ("how much does the kiln app cost", "How much is Kiln?"),
    ("price of kiln?", "How much is Kiln?"),
    ("how muhc is kiln", "How much is Kiln?"),
    ("is kiln a subscription or one time", "How much is Kiln?"),
    ("can i use kiln without internet", "Does Kiln work offline?"),
    ("can kiln run without wifi", "Does Kiln work offline?"),
    ("what do the model packs cost", "How much are packs?"),
    ("wat packs r there", "What are Kiln packs?"),
    ("how much r da packs", "How much are packs?"),
    ("custom traning cost?", "Do you offer custom training?"),
    ("how much for the $499 custom model", "What is the $499 option?"),
    ("where do i get kiln", "How do I get Kiln?"),
    ("how do I sign up for updates?", "Join the waitlist"),
    ("is there a way to get kiln right now", "How do I get Kiln?"),
    ("what's kiln about", "What is Kiln?"),
    ("what does zotiak make", "What does Zotiak do?"),
    ("how do i email zotiak", "How can I contact Zotiak?"),
])
def test_retest_matches_existing_answer_and_source(client, question, canonical):
    approved = client.post("/kbot/ask", json={"question": canonical}).json
    assert approved["source"].startswith("https://zotiak.ai/")
    result = client.post("/kbot/ask", json={"question": question})
    assert result.status_code == 200 and result.json == approved
    assert not client.get("/kbot/inbox").json["items"]


@pytest.mark.parametrize("question", [
    "Kiln vs ChatGPT", "Kiln vs chat GPT", "is Kiln better than ChatGPT",
    "what's the difference between Kiln and ChatGPT",
])
def test_kiln_vs_chatgpt_comparison_matches_brent_wording(client, question):
    canonical = client.post("/kbot/ask", json={"question": "How does Kiln compare to ChatGPT?"}).json
    assert canonical["source"] == "https://zotiak.ai/#kiln"
    assert "your own computer" in canonical["answer"] and "online" in canonical["answer"]
    assert client.post("/kbot/ask", json={"question": question}).json == canonical
    assert not client.get("/kbot/inbox").json["items"]


@pytest.mark.parametrize("canonical, variants", [
    ("Does Kiln work offline?", [
        "Can I run it without internet?", "Can I use Kiln offline?", "Does it work without a connection?",
        "Is Kiln private?", "Does anything leave my machine?", "Is Kiln private / does anything leave my machine?",
    ]),
    ("How much is Kiln?", [
        "How much does kiln cost?", "Is there a subscription?", "One-time or subscription?",
        "Is there a monthly fee?", "Do I have to pay monthly?", "Is it a subscription?",
    ]),
    ("How much are packs?", [
        "How much are the model packs?", "Price for the model packs", "How much do the packs cost?",
        "What are the Kiln packs?", "How much do model packs cost?",
        "Tell me about the price of the packs please", "Tell me about the packs",
        "What packs are there?", "Are there model packs?",
    ]),
    ("Do you offer custom training?", [
        "How much does custom training cost?", "How much is custom training?", "What is the $499 option?",
        "How do I request a custom model?", "How much is a custom LLM?", "Custom LLM for task automation",
        "How much does custom training run?", "What is the price of custom training?",
        "What does a custom model cost?", "How much for a custom model?", "What do I get for $499?",
        "Can you build me a model?", "Do you do custom work?",
    ]),
    ("How do I get Kiln?", [
        "How do I get on the waitlist?", "When is the Windows build out?", "How do I download Kiln?", "Sign me up",
        "When does Kiln come out?", "When is Kiln released?", "How can I try Kiln?",
        "Where do I sign up?", "How do I stay updated?",
    ]),
    ("How can I contact Zotiak?", [
        "What is your email address?", "Who do I email?", "How do I reach Brent?",
        "What is Zotiak's email?", "How do I get in touch?", "Contact information",
    ]),
])
def test_conversation_variants_match_approved_answer_and_source(client, canonical, variants):
    approved = client.post("/kbot/ask", json={"question": canonical}).json
    assert approved["source"].startswith("https://zotiak.ai/")
    for question in variants:
        result = client.post("/kbot/ask", json={"question": question, "contact": "tester@example.net"})
        assert result.json == approved, question
    assert not client.get("/kbot/inbox").json["items"]


@pytest.mark.parametrize("question", [
    "Is this a real person?", "Am I talking to a bot?", "Is this a bot?", "Are you a human?", "What is this bot?",
])
def test_identity_is_disclosed_without_escalation(client, question):
    result = client.post("/kbot/ask", json={"question": question, "contact": "alex@example.org"}).json
    assert "automated assistant" in result["answer"].lower()
    assert "Zotiak" in result["answer"]
    assert result["contact_url"] == result["source"] == "https://zotiak.ai/#about"
    assert not result["handoff"] and not client.get("/kbot/inbox").json["items"]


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
    assert "API phrasing is off" in response.text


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
