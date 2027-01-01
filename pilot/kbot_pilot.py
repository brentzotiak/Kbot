"""Small, isolated Flask app for the KBOT website-widget pilot.

The app stores each business's approved answer passages separately and only
searches the tenant selected by the public widget's business_id. It does not
send email or access the legacy KBOT backend/database.
"""

from __future__ import annotations

import os
import re
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from flask import Flask, jsonify, request, send_from_directory


DEFAULT_BUSINESS_ID = "demo"
STOP_WORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "do", "does",
    "for", "from", "how", "i", "in", "is", "it", "of", "on", "or",
    "our", "the", "this", "to", "we", "what", "when", "where", "who",
    "with", "you", "your",
}
GREETING_RE = re.compile(r"^(?:hi|hello|hey|good\s+(?:morning|afternoon|evening))[.!?\s]*$", re.I)
HUMAN_REQUEST_RE = re.compile(
    r"\b(?:"
    r"(?:i\s+)?(?:want|need|would\s+like)\s+to\s+(?:talk|speak|chat)\s+(?:to|with)\s+"
    r"(?:a\s+)?(?:human|person|agent|representative|someone)|"
    r"(?:connect|transfer)\s+me\s+(?:to|with)\s+(?:a\s+)?(?:human|person|agent|representative)|"
    r"(?:human|real\s+person|representative)\s+(?:please|now)|"
    r"please\s+(?:call|contact)\s+me"
    r")\b",
    re.I,
)


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _db_path(filename: str) -> Path:
    data_dir = Path(os.environ.get("KBOT_PILOT_DIR", "/tmp/kbot-pilot-data"))
    data_dir.mkdir(parents=True, exist_ok=True)
    return data_dir / filename


def _connect(path: Path) -> sqlite3.Connection:
    conn = sqlite3.connect(path, timeout=10)
    conn.row_factory = sqlite3.Row
    return conn


def _initialize(app: Flask) -> None:
    with _connect(app.config["KBOT_DB"]) as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS businesses (
                business_id TEXT PRIMARY KEY,
                contact_url TEXT NOT NULL DEFAULT ''
            );
            CREATE TABLE IF NOT EXISTS passages (
                id TEXT PRIMARY KEY,
                business_id TEXT NOT NULL,
                content TEXT NOT NULL,
                source_url TEXT NOT NULL,
                FOREIGN KEY (business_id) REFERENCES businesses(business_id)
            );
            CREATE INDEX IF NOT EXISTS passages_business_idx ON passages(business_id);
            """
        )
    with _connect(app.config["INBOX_DB"]) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS handoffs (
                id TEXT PRIMARY KEY,
                business_id TEXT NOT NULL,
                question TEXT NOT NULL,
                contact TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'queued'
            )
            """
        )
        columns = {row["name"] for row in conn.execute("PRAGMA table_info(handoffs)")}
        if "contact" not in columns:
            conn.execute("ALTER TABLE handoffs ADD COLUMN contact TEXT NOT NULL DEFAULT ''")
        conn.execute("CREATE INDEX IF NOT EXISTS handoffs_business_idx ON handoffs(business_id)")


def _business_id(data: dict[str, Any]) -> str:
    value = data.get("business_id", DEFAULT_BUSINESS_ID)
    return value.strip() if isinstance(value, str) and value.strip() else DEFAULT_BUSINESS_ID


def _terms(text: str) -> set[str]:
    return {word for word in re.findall(r"[a-z0-9]+", text.lower()) if word not in STOP_WORDS and len(word) > 1}


def _contact_url(app: Flask, business_id: str) -> str:
    with _connect(app.config["KBOT_DB"]) as conn:
        row = conn.execute("SELECT contact_url FROM businesses WHERE business_id = ?", (business_id,)).fetchone()
    return row["contact_url"] if row else ""


def _queue_handoff(app: Flask, business_id: str, question: str, contact: str = "") -> str:
    handoff_id = str(uuid.uuid4())
    with _connect(app.config["INBOX_DB"]) as conn:
        conn.execute(
            "INSERT INTO handoffs (id, business_id, question, contact, created_at) VALUES (?, ?, ?, ?, ?)",
            (handoff_id, business_id, question, contact, _utc_now()),
        )
    return handoff_id


def _optional_contact(data: dict[str, Any]) -> tuple[str | None, tuple[dict[str, str], int] | None]:
    contact = data.get("contact", "")
    if contact is None:
        contact = ""
    if not isinstance(contact, str):
        return None, ({"error": "contact must be a string"}, 400)
    contact = contact.strip()
    if len(contact) > 200:
        return None, ({"error": "contact must be 200 characters or fewer"}, 400)
    return contact, None


def _best_passage(app: Flask, business_id: str, question: str) -> sqlite3.Row | None:
    query_terms = _terms(question)
    if not query_terms:
        return None
    with _connect(app.config["KBOT_DB"]) as conn:
        rows = conn.execute(
            "SELECT content, source_url FROM passages WHERE business_id = ?", (business_id,)
        ).fetchall()
    best = None
    best_score = 0.0
    for row in rows:
        passage_terms = _terms(row["content"])
        if not passage_terms:
            continue
        score = len(query_terms & passage_terms) / len(query_terms)
        if score > best_score:
            best, best_score = row, score
    return best if best_score >= app.config["MIN_MATCH_SCORE"] else None


def create_app(test_config: dict[str, Any] | None = None) -> Flask:
    app = Flask(__name__, static_folder=None)
    app.config.update(
        KBOT_DB=str(_db_path("kbot.sqlite3")),
        INBOX_DB=str(_db_path("inbox.sqlite3")),
        MIN_MATCH_SCORE=0.5,
    )
    if test_config:
        app.config.update(test_config)
    _initialize(app)

    @app.get("/")
    def demo_page():
        prefix = request.script_root.rstrip("/")
        return f"""<!doctype html><html><head><meta charset=utf-8><title>KBOT pilot</title></head>
        <body><h1>KBOT pilot</h1><p>Demo widget page.</p>
        <p>Answers use preloaded demo passages. Refresh is manual in this pilot; no website crawl or automatic refresh runs. Phrase generation is not implemented.</p>
        <div id="kbot"></div><script async src="{prefix}/kbot/widget.js" data-business-id="demo"></script>
        <p><a href="{prefix}/kbot/contact">Contact the business</a></p></body></html>"""

    @app.get("/kbot/widget.js")
    def widget_js():
        return send_from_directory(Path(__file__).parent / "assets", "widget.js", mimetype="application/javascript")

    @app.get("/kbot/assets/<path:filename>")
    def widget_assets(filename: str):
        return send_from_directory(Path(__file__).parent / "assets", filename)

    @app.get("/kbot/refresh")
    def refresh():
        # Manual readiness endpoint only: seeded/approved passages are not
        # fetched or changed here; crawling is outside this pilot.
        with _connect(app.config["KBOT_DB"]) as conn:
            count = conn.execute("SELECT COUNT(*) AS n FROM passages").fetchone()["n"]
        return jsonify({"status": "ok", "indexed_passages": count, "checked_at": _utc_now()})

    @app.post("/kbot/ask")
    def ask():
        data = request.get_json(silent=True)
        if not isinstance(data, dict) or not isinstance(data.get("question"), str) or not data["question"].strip():
            return jsonify({"error": "JSON body must include a non-empty question string"}), 400
        question = data["question"].strip()
        business_id = _business_id(data)

        if GREETING_RE.fullmatch(question):
            return jsonify({"answer": "Hi! How can I help?", "source": None, "handoff": False})
        if HUMAN_REQUEST_RE.search(question):
            contact, error = _optional_contact(data)
            if error:
                return jsonify(error[0]), error[1]
            handoff_id = _queue_handoff(app, business_id, question, contact)
            return jsonify({
                "answer": "I’ve queued your request for a person from the business.",
                "source": None,
                "handoff": True,
                "handoff_id": handoff_id,
            })

        passage = _best_passage(app, business_id, question)
        if passage:
            return jsonify({
                "answer": passage["content"],
                "source": passage["source_url"],
                "handoff": False,
            })
        contact = _contact_url(app, business_id)
        response = {"answer": "I don’t have verified information about that. Please contact the business.", "source": None, "handoff": False}
        if contact:
            response["contact_url"] = contact
        return jsonify(response)

    @app.post("/kbot/handoff")
    def handoff():
        data = request.get_json(silent=True)
        if not isinstance(data, dict) or not isinstance(data.get("question"), str) or not data["question"].strip():
            return jsonify({"error": "JSON body must include a non-empty question string"}), 400
        contact, error = _optional_contact(data)
        if error:
            return jsonify(error[0]), error[1]
        business_id = _business_id(data)
        handoff_id = _queue_handoff(app, business_id, data["question"].strip(), contact)
        return jsonify({"queued": True, "handoff_id": handoff_id}), 201

    @app.get("/kbot/inbox")
    def inbox():
        business_id = request.args.get("business_id", DEFAULT_BUSINESS_ID)
        with _connect(app.config["INBOX_DB"]) as conn:
            rows = conn.execute(
                "SELECT id, question, contact, created_at, status FROM handoffs WHERE business_id = ? ORDER BY created_at",
                (business_id,),
            ).fetchall()
        return jsonify({"items": [dict(row) for row in rows]})

    @app.get("/kbot/contact")
    def contact():
        business_id = request.args.get("business_id", DEFAULT_BUSINESS_ID)
        return jsonify({"contact_url": _contact_url(app, business_id)})

    return app
