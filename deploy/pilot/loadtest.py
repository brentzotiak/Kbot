#!/usr/bin/env python3
"""KBOT pilot load test — run on the droplet (root), stdlib only.

Two phases so the public rate limit does not distort capacity numbers:
  A. public route check through https://app.zotiak.ai/kbot-pilot/ (basic auth,
     a handful of requests: 401 without auth, page, widget, ask, handoff, inbox,
     refresh).
  B. capacity run on the loopback (http://127.0.0.1:5066, what gunicorn sees
     after nginx strips the prefix): GET /kbot/refresh, then concurrent
     POST /kbot/ask, sampling box memory, service memory and CPU.

Usage (on the droplet):
    KBOT_PILOT_AUTH="kbot:<pw>" python3 loadtest.py \
        --public-base https://app.zotiak.ai/kbot-pilot \
        --local-base http://127.0.0.1:5066 \
        --concurrency 8 --requests 120
"""
import argparse
import base64
import json
import os
import sys
import threading
import time
import urllib.error
import urllib.request

SERVICE = "kbot-pilot.service"
APPROVED_QUESTIONS = [
    "How much is Kiln?",
    "What is Kiln?",
    "Does it work offline?",
    "How do I get Kiln?",
    "What does Zotiak do?",
    "hi",
]
UNKNOWN_QUESTION = "Do you offer helicopter lessons?"


def meminfo():
    out = {}
    with open("/proc/meminfo") as f:
        for line in f:
            k, v = line.split(":", 1)
            out[k] = int(v.strip().split()[0])
    return out


def cpu_ticks():
    with open("/proc/stat") as f:
        parts = f.readline().split()[1:]
    return sum(int(x) for x in parts), int(parts[3]) + int(parts[4])


def service_mem_mb():
    try:
        v = subprocess_out(["systemctl", "show", "-p", "MemoryCurrent", "--value", SERVICE])
        return None if v in ("", "[not set]") else int(v) // (1024 * 1024)
    except Exception:
        return None


def subprocess_out(cmd):
    import subprocess
    return subprocess.check_output(cmd, text=True, timeout=5).strip()


class Sampler(threading.Thread):
    daemon = True

    def __init__(self):
        super().__init__()
        self.stop = threading.Event()
        m = meminfo()
        self.base_available_kb = m["MemAvailable"]
        self.base_swap_used_kb = m["SwapTotal"] - m["SwapFree"]
        self.min_available_kb = None
        self.max_service_kb = 0
        self.max_cpu_pct = 0.0

    def run(self):
        prev_ticks, prev_time = cpu_ticks(), time.time()
        while not self.stop.is_set():
            m = meminfo()
            self.min_available_kb = min(self.min_available_kb or m["MemAvailable"], m["MemAvailable"])
            sm = service_mem_mb()
            if sm:
                self.max_service_kb = max(self.max_service_kb, sm)
            ticks, now = cpu_ticks(), time.time()
            dt = now - prev_time
            if dt > 0 and ticks[0] > prev_ticks[0]:
                busy = 100.0 * ((ticks[0] - prev_ticks[0]) - (ticks[1] - prev_ticks[1])) / (ticks[0] - prev_ticks[0])
                self.max_cpu_pct = max(self.max_cpu_pct, busy)
            prev_ticks, prev_time = ticks, now
            time.sleep(0.5)


def auth_header(auth):
    if not auth:
        return {}
    return {"Authorization": "Basic " + base64.b64encode(auth.encode()).decode()}


def request(url, headers, data=None, timeout=60):
    req = urllib.request.Request(url, data=data, headers=headers)
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return time.time() - t0, resp.status, resp.read()
    except urllib.error.HTTPError as e:
        return time.time() - t0, e.code, b""
    except Exception as e:  # noqa: BLE001
        return time.time() - t0, f"ERR:{type(e).__name__}", b""


def pct(values, p):
    if not values:
        return float("nan")
    values = sorted(values)
    return values[min(len(values) - 1, int(round((p / 100.0) * (len(values) - 1))))]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--public-base", default="https://app.zotiak.ai/kbot-pilot")
    ap.add_argument("--local-base", default="http://127.0.0.1:5066")
    ap.add_argument("--concurrency", type=int, default=8)
    ap.add_argument("--requests", type=int, default=120)
    ap.add_argument("--skip-public", action="store_true")
    args = ap.parse_args()

    auth = os.environ.get("KBOT_PILOT_AUTH", "")
    jh = {**auth_header(auth), "Content-Type": "application/json"}
    hh = auth_header(auth)
    pub = args.public_base.rstrip("/")
    loc = args.local_base.rstrip("/")

    if not args.skip_public:
        print("== A. public route check (basic auth, small volume) ==")
        checks = [
            ("GET / without auth (expect 401)", pub + "/", {}, None, 401),
            ("GET /kbot-pilot/ with auth", pub + "/", hh, None, 200),
            ("GET widget.js", pub + "/kbot/widget.js", hh, None, 200),
            ("POST ask hi", pub + "/kbot/ask", jh, {"question": "hi"}, 200),
            ("POST ask price", pub + "/kbot/ask", jh, {"question": "How much is Kiln?"}, 200),
            ("POST ask unknown", pub + "/kbot/ask", jh, {"question": UNKNOWN_QUESTION}, 200),
            ("POST ask human + test contact", pub + "/kbot/ask", jh,
             {"question": "I want to talk to a human", "contact": "test@example.com"}, 200),
            ("GET inbox", pub + "/kbot/inbox", hh, None, 200),
            ("GET refresh", pub + "/kbot/refresh", hh, None, 200),
        ]
        for name, url, headers, data, expect in checks:
            body = json.dumps(data).encode() if data else None
            lat, status, raw = request(url, headers, data=body)
            ok = "ok" if status == expect else "UNEXPECTED"
            snippet = ""
            if status == 200 and raw:
                try:
                    snippet = " " + json.dumps(json.loads(raw))[:160]
                except Exception:
                    snippet = ""
            print(f"[{ok}] {name}: {status} ({lat:.2f}s){snippet}")

    sampler = Sampler()
    sampler.start()
    print("\n== B. capacity on loopback (nginx bypassed) ==", flush=True)
    t0 = time.time()
    lat, status, raw = request(loc + "/kbot/refresh", {}, timeout=120)
    print(f"GET /kbot/refresh: status={status} time={time.time()-t0:.1f}s body={raw[:120]!r}")

    results = []
    lock = threading.Lock()
    counter = {"i": 0}

    def worker():
        while True:
            with lock:
                i = counter["i"]
                if i >= args.requests:
                    return
                counter["i"] = i + 1
            pool = APPROVED_QUESTIONS + [UNKNOWN_QUESTION]
            q = pool[i % len(pool)]
            body = json.dumps({"question": q}).encode()
            lat, st, _ = request(loc + "/kbot/ask", {"Content-Type": "application/json"}, data=body)
            with lock:
                results.append((lat, st, q))

    workers = [threading.Thread(target=worker) for _ in range(args.concurrency)]
    t0 = time.time()
    for w in workers:
        w.start()
    for w in workers:
        w.join()
    elapsed = time.time() - t0
    sampler.stop.set()
    sampler.join(timeout=2)

    lats = [r[0] for r in results]
    ok = [r for r in results if r[1] == 200]
    bad = [r for r in results if r[1] != 200]
    m = meminfo()
    print("\n== result ==")
    print(f"asks: {len(results)} in {elapsed:.1f}s ({len(results)/elapsed:.1f} req/s), concurrency {args.concurrency}")
    print(f"HTTP 200: {len(ok)}  other: {len(bad)}")
    if bad:
        codes = {}
        for r in bad:
            codes[r[1]] = codes.get(r[1], 0) + 1
        print("non-200 codes:", codes)
    print(f"latency s: p50={pct(lats,50):.3f} p95={pct(lats,95):.3f} max={max(lats):.3f}")
    print(f"box MemAvailable: before={sampler.base_available_kb/1024:.0f} MB  min={sampler.min_available_kb/1024:.0f} MB  now={m['MemAvailable']/1024:.0f} MB")
    print(f"swap used: before={sampler.base_swap_used_kb/1024:.0f} MB  now={(m['SwapTotal']-m['SwapFree'])/1024:.0f} MB")
    print(f"service memory peak: {sampler.max_service_kb:.0f} MB (MemoryCurrent, cap 256 MB)")
    print(f"box CPU peak: {sampler.max_cpu_pct:.0f}% of 1 vCPU")
    print(f"load average now: {os.getloadavg()}")


if __name__ == "__main__":
    sys.exit(main())
