#!/usr/bin/env python3
"""KBOT pilot load test — run on the droplet (root), stdlib only.

Measures what the pilot costs while it works: the weekly refresh and
representative concurrent traffic, recording peak RAM/CPU for
kbot-pilot.service and the free memory left on the shared 1 vCPU / 1 GB box.

Usage (on the droplet):
    KBOT_PILOT_AUTH="user:pass" python3 loadtest.py \
        --base https://app.zotiak.ai/kbot-pilot \
        --refresh-path /kbot/refresh \
        --questions questions.txt --concurrency 8 --requests 120

The result is printed as a short table to paste into the KBOT room.
"""
import argparse
import base64
import json
import os
import statistics
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request

SERVICE = "kbot-pilot.service"
DEFAULT_QUESTIONS = [
    "What does Zotiak do?",
    "How much does a script cost?",
    "What are your support hours?",
    "Do you build websites?",
    "I want to talk to a human",
    "What is the refund policy?",
    "Where are you based?",
    "Can I see a demo?",
]


def meminfo():
    out = {}
    with open("/proc/meminfo") as f:
        for line in f:
            k, v = line.split(":", 1)
            out[k] = int(v.strip().split()[0])  # kB
    return out


def cpu_ticks():
    with open("/proc/stat") as f:
        parts = f.readline().split()[1:]
    total = sum(int(x) for x in parts)
    idle = int(parts[3]) + int(parts[4])
    return total, idle


def service_mem_kb():
    try:
        v = subprocess.check_output(
            ["systemctl", "show", "-p", "MemoryCurrent", "--value", SERVICE],
            text=True, timeout=5,
        ).strip()
        return None if v in ("", "[not set]") else int(v) // 1024
    except Exception:
        return None


class Sampler(threading.Thread):
    """Samples box memory, service memory and service CPU while work runs."""

    daemon = True

    def __init__(self):
        super().__init__()
        self.stop = threading.Event()
        self.min_available_kb = None
        self.base_available_kb = None
        self.max_service_kb = 0
        self.max_cpu_pct = 0.0
        m = meminfo()
        self.base_available_kb = m["MemAvailable"]
        self.base_swap_used_kb = m["SwapTotal"] - m["SwapFree"]
        self._last = None

    def run(self):
        prev_ticks = cpu_ticks()
        prev_time = time.time()
        while not self.stop.is_set():
            m = meminfo()
            avail = m["MemAvailable"]
            self.min_available_kb = avail if self.min_available_kb is None else min(self.min_available_kb, avail)
            sm = service_mem_kb()
            if sm:
                self.max_service_kb = max(self.max_service_kb, sm)
            ticks = cpu_ticks()
            now = time.time()
            dt = now - prev_time
            if dt > 0:
                dt_t, dt_i = ticks[0] - prev_ticks[0], ticks[1] - prev_ticks[1]
                busy = 100.0 * (dt_t - dt_i) / dt_t if dt_t else 0.0
                self.max_cpu_pct = max(self.max_cpu_pct, busy)
            prev_ticks, prev_time = ticks, now
            time.sleep(0.5)


def auth_header(auth):
    if not auth:
        return {}
    token = base64.b64encode(auth.encode()).decode()
    return {"Authorization": "Basic " + token}


def request(url, headers, data=None, timeout=60):
    req = urllib.request.Request(url, data=data, headers=headers)
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            body = resp.read()
            return time.time() - t0, resp.status, len(body)
    except urllib.error.HTTPError as e:
        return time.time() - t0, e.code, 0
    except Exception as e:  # noqa: BLE001
        return time.time() - t0, f"ERR:{type(e).__name__}", 0


def pct(values, p):
    if not values:
        return float("nan")
    values = sorted(values)
    idx = min(len(values) - 1, int(round((p / 100.0) * (len(values) - 1))))
    return values[idx]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="https://app.zotiak.ai/kbot-pilot")
    ap.add_argument("--ask-path", default="/kbot/ask")
    ap.add_argument("--refresh-path", default="/kbot/refresh")
    ap.add_argument("--questions", help="one question per line; defaults to a built-in set")
    ap.add_argument("--concurrency", type=int, default=8)
    ap.add_argument("--requests", type=int, default=120)
    args = ap.parse_args()

    base = args.base.rstrip("/")
    headers = auth_header(os.environ.get("KBOT_PILOT_AUTH", ""))
    headers["Content-Type"] = "application/json"

    questions = DEFAULT_QUESTIONS
    if args.questions:
        with open(args.questions) as f:
            questions = [q.strip() for q in f if q.strip()]

    sampler = Sampler()
    sampler.start()

    print("== refresh ==")
    if args.refresh_path:
        lat, status, size = request(base + args.refresh_path, auth_header(os.environ.get("KBOT_PILOT_AUTH", "")), timeout=300)
        print(f"GET {args.refresh_path}: status={status} time={lat:.1f}s bytes={size}")
    else:
        print("skipped")

    print("== traffic ==", flush=True)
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
            q = questions[i % len(questions)]
            body = json.dumps({"question": q}).encode()
            lat, status, _ = request(base + args.ask_path, headers, data=body)
            with lock:
                results.append((lat, status, q))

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
    print(f"requests: {len(results)} in {elapsed:.1f}s ({len(results)/elapsed:.1f} req/s), concurrency {args.concurrency}")
    print(f"ok(200): {len(ok)}  other: {len(bad)}")
    if bad:
        codes = {}
        for r in bad:
            codes[r[1]] = codes.get(r[1], 0) + 1
        print("non-200 codes:", dict(sorted(codes.items(), key=lambda kv: str(kv[0]))))
    print(f"latency s: p50={pct(lats,50):.2f} p95={pct(lats,95):.2f} p99={pct(lats,99):.2f} max={max(lats):.2f}")
    print(f"box MemAvailable: before={sampler.base_available_kb/1024:.0f} MB  min={sampler.min_available_kb/1024:.0f} MB  now={m['MemAvailable']/1024:.0f} MB")
    print(f"swap used: before={sampler.base_swap_used_kb/1024:.0f} MB  now={(m['SwapTotal']-m['SwapFree'])/1024:.0f} MB")
    print(f"service memory peak: {sampler.max_service_kb:.0f} MB (cap 256 MB)")
    print(f"box CPU peak: {sampler.max_cpu_pct:.0f}% of 1 vCPU")
    print(f"load average now: {os.getloadavg()}")


if __name__ == "__main__":
    sys.exit(main())
