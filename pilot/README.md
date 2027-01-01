# KBOT pilot app

This Flask pilot runs independently of `backend/`. It serves one business per
protected mount. Keep the entire mount behind the proxy's authentication,
including the inbox. The app does not implement logins or send email.

## Local run and tests

From the repository root, with Python 3.11+:

```sh
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt pytest==9.2.0
.venv/bin/python -m pytest -q
KBOT_PILOT_DIR="$HOME/.kbot-pilot" .venv/bin/python -m flask --app pilot.kbot_pilot:create_app run
```

Optional browser checks: install `playwright==1.66.1` separately, install
Chromium with Playwright or set `KBOT_CHROMIUM` to an existing executable, then
run `.venv/bin/python -m pytest -q pilot/tests/browser_smoke.py`. They use a
temporary database and a local `/kbot-pilot/` mount.

## App contract

The service loads `wsgi:app` from the repository root. The proxy strips
`/kbot-pilot/` once. The worker consumes `SCRIPT_NAME=/kbot-pilot` at startup
and restores it in the WSGI environment for links, not route matching.
`GET /` embeds `/kbot/widget.js`, which loads the panel at `/kbot/assets/`.

- `POST /kbot/ask` takes `{"question":"How much is Kiln?"}`. Approved question
  variants match after case, punctuation and whitespace normalization. Unknown
  questions with a valid test contact queue the question and contact in the
  inbox; without a contact they offer a direct link instead. Greetings and
  approved answers, including bot identity, never queue requests.
- An explicit request such as `{"question":"Please call me","contact":"alex@example.org"}`
  queues via `/kbot/ask` or `POST /kbot/handoff`. The latter always requires
  an explicit request, which can include a topic. Contact is optional; only
  `.test` or `example.com`, `example.org`, `example.net` addresses are accepted.
  `business_id` cannot switch sites.
- `GET /kbot/inbox` returns the latest 100 requests as JSON, or HTML for browsers.
  Use fictional details only. Data and the budget live in `KBOT_PILOT_DIR/inbox.sqlite3`.
- Startup, `python -m pilot.seed_demo` and `GET /kbot/refresh` rebuild the
  approved index from `pilot/approved/zotiak.json`. Update the revision, evidence,
  approved wording and question variants together after review. Refresh is
  manual, not a live crawl. It does not delete inbox entries or reset the budget.

## Request IDs for API callers

`request_id` is optional. Omit it to let the server generate a fresh
`handoff_id` for each save. For safe retries, generate a UUID before the
first call and reuse it with the same question and contact, for example:

```json
{"question":"Please call me","request_id":"c6055109-60fd-47ea-b4ba-08ed90a99753"}
```

`POST /kbot/handoff` and any `POST /kbot/ask` that queues a request
(explicit human request or unanswered question with a test contact) validate
the ID before saving. A non-UUID such as `curl-123` returns HTTP 400
`Invalid request ID.` and saves nothing. Reusing an ID with different
request details returns 409. An `/ask` that does not queue ignores the ID.

## Optional API phrasing

Off by default ($0). Only Spark should set `KBOT_PHRASE_API_KEY` and
`KBOT_PHRASE_MONTHLY_CENTS` via `/opt/kbot-pilot/pilot.env` (0600).
Missing settings or a limit outside 1–100 cents disable calls. Only the
public excerpt and approved wordings for entries with a `short` variant are
sent to Anthropic. Customer input is never sent. Output must exactly match
the approved short answer; otherwise the full approved answer is used.

One cent per attempt is reserved atomically before sending, including failed
attempts, across workers in each UTC calendar month. No retries. This caps
calls conservatively, not a measurement of the invoice. Requests are bounded
at 2 KiB and 96 output tokens on `claude-haiku-5-5`. Before enabling, confirm
current rates and set a provider-side spend limit as well. Preserve the database
across restarts and releases: deleting it would also delete the reservations.
