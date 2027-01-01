"""One local SQLite file. No visitor-supplied pages, identifiers or database paths."""

import json
import re
import sqlite3
from contextlib import closing, contextmanager
from urllib.parse import urlsplit

from flask import current_app


@contextmanager
def database():
    with closing(sqlite3.connect(current_app.config["INBOX_DB"], timeout=3)) as db:
        db.row_factory = sqlite3.Row
        with db:
            yield db


def normalize(text):
    return " ".join(re.findall(r"\w+", text.casefold()))


def initialize():
    with database() as db:
        db.executescript("""
            CREATE TABLE IF NOT EXISTS answers (
                business_id TEXT NOT NULL, question TEXT NOT NULL, answer TEXT NOT NULL,
                short TEXT, source TEXT NOT NULL, excerpt TEXT NOT NULL,
                PRIMARY KEY (business_id, question)
            );
            CREATE TABLE IF NOT EXISTS handoffs (
                id TEXT PRIMARY KEY, business_id TEXT NOT NULL, question TEXT NOT NULL,
                contact TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'queued'
            );
            CREATE INDEX IF NOT EXISTS handoffs_business_idx ON handoffs(business_id);
            CREATE TABLE IF NOT EXISTS phrase_budget (
                month TEXT PRIMARY KEY, reserved_cents INTEGER NOT NULL
            );
        """)
        columns = {row["name"] for row in db.execute("PRAGMA table_info(handoffs)")}
        if "contact" not in columns:
            db.execute("ALTER TABLE handoffs ADD COLUMN contact TEXT NOT NULL DEFAULT ''")


def refresh():
    """Rebuild one business's index atomically from its reviewed page snapshot."""
    config = current_app.config
    business = config["BUSINESS_ID"]
    site = json.loads(config["APPROVED_FILE"].read_text(encoding="utf-8"))
    page = site["page"]
    if (site["business_id"] != business or not site["facts"] or
            urlsplit(page).scheme != "https" or not urlsplit(page).hostname):
        raise ValueError("Invalid approved page")

    def link(section):
        if not re.fullmatch(r"(?:#[\w-]+)?", section):
            raise ValueError("Sources must stay on the approved page")
        return page + section

    rows = []
    prompts = []
    for fact in site["facts"]:
        excerpt, answer = fact["excerpt"].strip(), fact["answer"].strip()
        if not excerpt or not answer or not fact["questions"]:
            raise ValueError("Missing evidence")
        prompts.append(fact["questions"][0])
        for question in fact["questions"]:
            key = normalize(question)
            if not key:
                raise ValueError("Empty question")
            rows.append((business, key, answer, fact.get("short"), link(fact["section"]), excerpt))
    details = {
        "id": business, "name": site["name"], "contact": link(site["contact"]),
        "prompts": prompts[:4], "revision": site["revision"], "count": len(site["facts"]),
    }
    with database() as db:
        db.execute("DELETE FROM answers WHERE business_id = ?", (business,))
        db.executemany("""
            INSERT INTO answers (business_id, question, answer, short, source, excerpt)
            VALUES (?, ?, ?, ?, ?, ?)
        """, rows)
    config["SITE"] = details
    return details


def lookup(question):
    with database() as db:
        return db.execute("""
            SELECT answer, short, source, excerpt FROM answers
            WHERE business_id = ? AND question = ?
        """, (current_app.config["BUSINESS_ID"], normalize(question))).fetchone()


def reserve_phrase_call(limit_cents):
    """Commit one cent before network I/O. Charge even timeouts, across all workers."""
    with database() as db:
        result = db.execute("""
            INSERT INTO phrase_budget (month, reserved_cents)
            SELECT strftime('%Y-%m', 'now'), 1 WHERE ? >= 1
            ON CONFLICT(month) DO UPDATE SET reserved_cents = reserved_cents + 1
            WHERE reserved_cents < ?
        """, (limit_cents, limit_cents))
        return result.rowcount == 1
