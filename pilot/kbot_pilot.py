"""Isolated pilot: one server-selected business per protected mount."""

from __future__ import annotations

import os
import re
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from flask import Flask, jsonify, redirect, render_template, request, send_from_directory

from . import phrasing, storage


SALUTATION = r"(?:hi|hello|hey|good (?:morning|afternoon|evening))(?: there| kbot)?"
PRESENCE = r"(?:is )?(?:anyone|anybody|someone) (?:out )?(?:there|around)|(?:anyone|anybody) around"
GREETING_RE = re.compile(rf"{SALUTATION}|(?:{SALUTATION} )?{PRESENCE}|{PRESENCE}")
PERSON = r"(?:(?:a|an) )?(?:(?:real |live )?(?:human(?: agent)?|person|agent)|representative|manager|someone)"
HUMAN_REQUEST_RE = re.compile(
    r"(?:(?:hi|hello|hey)(?: there)? )?(?:"
    rf"please {PERSON}|{PERSON} (?:please|now)|"
    rf"(?:please )?(?:(?:i )?(?:want|need|would like)|i d like) {PERSON}|"
    r"(?:please )?(?:(?:i )?(?:want|need|would like) to |i d like to |(?:can|could|may) i )?"
    rf"(?:(?:talk|speak|chat) (?:to|with) |get |reach ){PERSON}|"
    rf"(?:(?:can|could) you )?(?:please )?(?:connect|transfer|put) me (?:to|through to|with) {PERSON}|"
    r"(?:(?:can|could) you )?(?:please )?(?:call|contact) me"
    r")(?: please| now)?"
    # Allow a topic after the request, never a request buried in a question or denial.
    r"(?: (?:about|regarding|concerning|for|to discuss|because|with regard to) .+)?"
)
TEST_EMAIL = re.compile(r"[\w.+-]+@(?:example\.(?:com|org|net)|[\w.-]+\.test)", re.I)


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _queue_handoff(business, data, question, contact):
    try:
        key = str(uuid.UUID(str(data["request_id"]))) if "request_id" in data else str(uuid.uuid4())
    except ValueError:
        return jsonify(error="Invalid request ID."), 400
    with storage.database() as db:
        inserted = db.execute(
            "INSERT INTO handoffs (id, business_id, question, contact, created_at) VALUES (?, ?, ?, ?, ?) "
            "ON CONFLICT(id) DO NOTHING", (key, business, question, contact, _utc_now()),
        )
        if not inserted.rowcount and not db.execute(
            "SELECT 1 FROM handoffs WHERE id=? AND business_id=? AND question=? AND contact=?",
            (key, business, question, contact),
        ).fetchone():
            return jsonify(error="Request ID already used."), 409
    return jsonify(
        answer="Queued in the pilot test inbox. No email was sent.",
        source=None, queued=True, handoff=True, handoff_id=key,
    ), 201 if request.endpoint == "handoff" else 200


def create_app(test_config: dict[str, Any] | None = None) -> Flask:
    app = Flask(__name__, static_folder=None)
    data_dir = Path(os.environ.get("KBOT_PILOT_DIR") or Path.home() / ".kbot-pilot")
    app.config.update(
        INBOX_DB=data_dir / "inbox.sqlite3",
        BUSINESS_ID="zotiak",
        APPROVED_FILE=Path(__file__).parent / "approved" / "zotiak.json",
        MAX_CONTENT_LENGTH=8192,
    )
    if test_config:
        app.config.update(test_config)
    business = app.config["BUSINESS_ID"]
    Path(app.config["INBOX_DB"]).parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with app.app_context():
        storage.initialize()
        storage.refresh()

    @app.before_request
    def check_scope():
        if any(value != business for value in request.args.getlist("business_id")):
            return jsonify(error="Unknown business."), 404

    @app.errorhandler(sqlite3.Error)
    def storage_error(error):
        return jsonify(error="Pilot storage unavailable. No save confirmed."), 503

    @app.get("/")
    def demo_page():
        return render_template("demo.html", site=app.config["SITE"], phrasing=bool(phrasing.monthly_limit()))

    @app.get("/kbot/widget.js")
    def widget_js():
        return send_from_directory(Path(__file__).parent / "assets", "widget.js", mimetype="application/javascript")

    @app.get("/kbot/assets/")
    def panel():
        return render_template("panel.html", site=app.config["SITE"])

    @app.get("/kbot/assets/<path:filename>")
    def widget_assets(filename: str):
        return send_from_directory(Path(__file__).parent / "assets", filename)

    @app.get("/kbot/refresh")
    def refresh():
        try:
            site = storage.refresh()
        except (OSError, ValueError, KeyError, TypeError, AttributeError, sqlite3.Error):
            return jsonify(error="Refresh failed. Previous index retained."), 503
        return jsonify(status="ok", indexed_passages=site["count"],
                       revision=site["revision"], checked_at=_utc_now(), mode="approved_snapshot")

    @app.post("/kbot/ask")
    @app.post("/kbot/handoff", endpoint="handoff")
    def ask():
        data = request.get_json(silent=True)
        if not isinstance(data, dict) or not isinstance(data.get("question"), str):
            return jsonify(error="Include a question string."), 400
        if data.get("business_id", business) != business:
            return jsonify(error="Unknown business."), 404
        question = data["question"].strip()
        if not 1 <= len(question) <= 500:
            return jsonify(error="Enter a question of up to 500 characters."), 400
        if "contact" in data and "email" in data and data["contact"] != data["email"]:
            return jsonify(error="Use one test contact."), 400
        contact = data.get("contact", data.get("email", ""))
        if not isinstance(contact, str) or len(contact) > 200:
            return jsonify(error="Invalid test contact."), 400
        contact = contact.strip()
        if (contact and not TEST_EMAIL.fullmatch(contact)) or "@" in question:
            return jsonify(error="Use test addresses only, e.g. alex@example.com."), 400

        text = storage.normalize(question)
        if HUMAN_REQUEST_RE.fullmatch(text):
            return _queue_handoff(business, data, question, contact)
        if request.endpoint == "handoff":
            return jsonify(error="An explicit request for a person is required."), 400
        if GREETING_RE.fullmatch(text):
            return jsonify(answer="Hi! How can I help?", source=None, handoff=False, greeting=True)

        passage = storage.lookup(question)
        if passage:
            reply = dict(answer=phrasing.answer(passage), source=passage["source"], handoff=False)
            if passage["source"] == app.config["SITE"]["contact"]:
                reply["contact_url"] = passage["source"]
            return jsonify(reply)
        if contact:
            return _queue_handoff(business, data, question, contact)
        return jsonify(answer="I don’t have verified information about that. Please contact the business.",
                       source=None, handoff=False, contact_url=app.config["SITE"]["contact"])

    @app.get("/kbot/inbox")
    def inbox():
        with storage.database() as conn:
            rows = conn.execute(
                "SELECT id, question, contact, created_at, status FROM handoffs WHERE business_id = ? "
                "ORDER BY created_at DESC LIMIT 100", (business,),
            ).fetchall()
        if request.accept_mimetypes.best_match(["application/json", "text/html"]) == "text/html":
            response = app.make_response(render_template("inbox.html", items=rows, site=app.config["SITE"]))
        else:
            response = jsonify(items=[dict(row) for row in rows])
        response.cache_control.no_store = True
        response.vary.add("Accept")
        return response

    @app.get("/kbot/contact")
    def contact():
        if request.accept_mimetypes.best_match(["application/json", "text/html"]) == "text/html":
            return redirect(app.config["SITE"]["contact"])
        return jsonify(contact_url=app.config["SITE"]["contact"])

    return app
