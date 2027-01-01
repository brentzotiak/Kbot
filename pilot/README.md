# KBOT pilot app

This is the isolated Flask widget pilot, separate from the legacy `backend/`
application. It uses a dedicated SQLite database and test inbox; it does not
send email, crawl live websites, or call the phrase-generation API.

## Local run and tests

```sh
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt pytest
KBOT_PILOT_DIR=/tmp/kbot-pilot-data .venv/bin/python -m flask --app pilot.kbot_pilot:create_app run
.venv/bin/pytest -q
```

The pilot exposes `GET /kbot/refresh`, `POST /kbot/ask` with JSON
`{"question":"...","business_id":"..."}`, `POST /kbot/handoff`, and
`GET /kbot/inbox?business_id=...`. The server's `/kbot-pilot/` prefix is
stripped by the reverse proxy and represented by WSGI `SCRIPT_NAME`.

Run `.venv/bin/python -m pilot.seed_demo` once to insert the idempotent demo
business and approved Zotiak passages sourced from the published homepage.
Other approved passages and their
source URLs must be added to the tenant's `passages` table; only passages for
the requested business are searched. A greeting returns a simple greeting,
an explicit human request is queued, and unmatched questions return a contact
fallback. `/kbot/refresh` currently reports indexed-passage count only.
Refresh is manual: there is no fetch, crawl, or automatic weekly refresh in
this pilot. Human handoffs may include an optional test contact string;
nothing is emailed or sent externally. Phrase generation is not implemented.
