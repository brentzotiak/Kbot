"""Idempotently seed approved, public Zotiak demo passages for the pilot."""

from __future__ import annotations

import sqlite3

from pilot.kbot_pilot import DEFAULT_BUSINESS_ID, create_app


DEMO_CONTACT_URL = "mailto:brent.zotiak@gmail.com"
DEMO_PASSAGES = (
    (
        "what-zotiak-does",
        "Zotiak builds local AI products, including Kiln, a host for large language models on your own computer.",
        "https://zotiak.ai/",
    ),
    (
        "scripts",
        "Kiln's software-control models work with OpenSCAD, Blender Python, and ComfyUI workflows.",
        "https://zotiak.ai/",
    ),
    (
        "pricing",
        "Zotiak's custom LLM for task automation starts from $499; Kiln packs are priced at $19–$39.",
        "https://zotiak.ai/",
    ),
    (
        "contact",
        "The Zotiak homepage lists brent.zotiak@gmail.com as its contact email.",
        "https://zotiak.ai/",
    ),
)


def seed_demo(db_path: str) -> None:
    with sqlite3.connect(db_path) as conn:
        conn.execute(
            "INSERT INTO businesses (business_id, contact_url) VALUES (?, ?) "
            "ON CONFLICT(business_id) DO UPDATE SET contact_url = excluded.contact_url",
            (DEFAULT_BUSINESS_ID, DEMO_CONTACT_URL),
        )
        for passage_id, content, source_url in DEMO_PASSAGES:
            conn.execute(
                "INSERT INTO passages (id, business_id, content, source_url) VALUES (?, ?, ?, ?) "
                "ON CONFLICT(id) DO UPDATE SET business_id = excluded.business_id, "
                "content = excluded.content, source_url = excluded.source_url",
                (f"demo-{passage_id}", DEFAULT_BUSINESS_ID, content, source_url),
            )


def main() -> None:
    app = create_app()
    seed_demo(app.config["KBOT_DB"])
    print(f"Seeded {len(DEMO_PASSAGES)} approved demo passages for {DEFAULT_BUSINESS_ID}.")


if __name__ == "__main__":
    main()
