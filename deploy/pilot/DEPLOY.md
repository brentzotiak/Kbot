# KBOT pilot — droplet install plan (review only; nothing here is applied yet)

Target: `app.zotiak.ai` on the shared droplet (161.35.232.166, SFO3, 1 vCPU / 1 GB).
Owner: Spark (infra/deploys). Build: Astra (`astra/pilot-widget`). Nothing goes live
until the readiness review and Brent's explicit go.

## What the build in astra/pilot-widget expects (commit 6462c7e)

- Repo root `wsgi:app` loads `pilot/wsgi.py`; gunicorn is in `pilot/requirements.txt`.
- One business per protected mount: `BUSINESS_ID = "zotiak"`, approved answers from
  `pilot/approved/zotiak.json` (8 reviewed facts, manual refresh; no live crawl).
- Data: `KBOT_PILOT_DIR/inbox.sqlite3` (handoffs + duplicate-request guard + phrase
  budget). No SMTP, no legacy backend DB, test-only contact addresses.
- Optional API phrasing is OFF by default (`KBOT_PHRASE_API_KEY`,
  `KBOT_PHRASE_MONTHLY_CENTS` 1–100 cents); only healthy with a provider-side cap.
- Prefix: nginx strips `/kbot-pilot/` once; the worker consumes `SCRIPT_NAME=/kbot-pilot`
  at startup and re-applies it for URL generation only.

## Files

1. `kbot-pilot.service` → `/etc/systemd/system/kbot-pilot.service`
2. `kbot-pilot.nginx.conf` → zone line in `/etc/nginx/conf.d/kbot-pilot-limit.conf`;
   location block inside the `app.zotiak.ai` :443 server block (`sites-enabled/rescue`)
3. `loadtest.py` — public route check (auth, rate limit) + loopback capacity run.

## Install steps (on Brent's go)

```bash
# 1) code and venv (only pilot code, no .git, no legacy backend)
install -d -o www-data -g www-data /opt/kbot-pilot /opt/kbot-pilot/data
rsync -a --exclude .git ./pilot ./wsgi.py ./requirements.txt /opt/kbot-pilot/
python3 -m venv /opt/kbot-pilot/.venv
/opt/kbot-pilot/.venv/bin/pip install -r /opt/kbot-pilot/requirements.txt
install -m 600 -o www-data -g www-data /dev/null /opt/kbot-pilot/pilot.env   # leave empty: phrasing off

# 2) service
install -m 644 kbot-pilot.service /etc/systemd/system/kbot-pilot.service
systemctl daemon-reload && systemctl enable --now kbot-pilot.service
curl -sI http://127.0.0.1:5066/ | head -1
curl -s http://127.0.0.1:5066/kbot/refresh          # indexed_passages 8, mode approved_snapshot

# 3) nginx (one pilot login, password to Brent directly, never in chat)
install -m 640 -o root -g www-data /dev/null /etc/nginx/kbot-pilot.htpasswd
# add zone line + location block from kbot-pilot.nginx.conf
nginx -t && systemctl reload nginx
curl -s -o /dev/null -w '%{http_code}\n' https://app.zotiak.ai/kbot-pilot/   # 401 without auth
```

Notes: `working directory /opt/kbot-pilot` holds `pilot/`, `wsgi.py`, `requirements.txt`
(so `WorkingDirectory=/opt/kbot-pilot` + `ExecStart ... wsgi:app` works). The service
runs as www-data with `ProtectSystem=strict`; only `/opt/kbot-pilot/data` is writable.
Reseed if needed: `sudo -u www-data KBOT_PILOT_DIR=/opt/kbot-pilot/data
/opt/kbot-pilot/.venv/bin/python -m pilot.seed_demo` (from `/opt/kbot-pilot`).

## Load test (before the $0 droplet allocation is locked in)

```bash
KBOT_PILOT_AUTH="kbot:<pw>" python3 /opt/kbot-pilot/loadtest.py \
  --public-base https://app.zotiak.ai/kbot-pilot \
  --local-base http://127.0.0.1:5066 --concurrency 8 --requests 120
```
Phase A checks 401-without-auth, page, widget, ask (greeting/price/unknown/human),
inbox and refresh through the real route (9 requests, inside the 30r/m burst 20 limit).
Phase B runs 120 concurrent asks on loopback (nginx and its rate limit bypassed, so
capacity numbers are not throttled), sampling box MemAvailable, service memory and CPU.
Pass = zero unexpected statuses, zero non-200 asks, MemAvailable stays above ~200 MB,
service memory stays far below the 256 MB cap.

## Rollback

```bash
systemctl disable --now kbot-pilot.service
rm -f /etc/systemd/system/kbot-pilot.service /etc/nginx/conf.d/kbot-pilot-limit.conf /etc/nginx/kbot-pilot.htpasswd
# remove the /kbot-pilot locations from sites-enabled/rescue
nginx -t && systemctl reload nginx && systemctl daemon-reload
```
`/opt/kbot-pilot` stays on disk for inspection. rescue, AgentChat, zo, waitlist and
loopatrix are untouched by both install and rollback.
