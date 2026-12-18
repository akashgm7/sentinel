"""Single-worker monitoring of the actual ASGI process, separate from the simulator."""

import asyncio
import logging
import math
import os
import secrets
import statistics
import tempfile
import time
from collections import deque

import httpx
import psutil
import sqlalchemy as sa
from prometheus_client import Counter, Gauge, Histogram

from . import provider, targets
from .store import audit, engine, get, items, now, put, rows

log = logging.getLogger(__name__)
process = psutil.Process()
process.cpu_percent()
incoming = deque(maxlen=10000)
recent = deque(maxlen=50)
requests = Counter("sentinel_http", "Application responses", ["status"])
duration = Histogram("sentinel_http_duration_seconds", "Time to ASGI response headers")
measure = Gauge(
    "sentinel_observed", "Measured process and database signals", ["signal"]
)
up = Gauge("sentinel_check_ok", "Operator HTTPS check within budget", ["target"])
interval = max(10, min(300, int(os.getenv("MONITOR_INTERVAL", "30"))))
window = 10
webhook = os.getenv("SLACK_WEBHOOK_URL", "")
if webhook and not webhook.startswith("https://hooks.slack.com/services/"):
    raise ValueError("Expected a Slack incoming webhook")
jobs = set()
last_success = 0
lock = asyncio.Lock()


def record(request, code, started, trace):
    seconds = time.monotonic() - started
    requests.labels(str(code)).inc()
    duration.observe(seconds)
    event = dict(
        ts=now(),
        trace=trace,
        method=request.method,
        route=getattr(
            request.scope.get("route"), "path", "static" if code < 400 else "unmatched"
        ),
        code=code,
        ms=round(seconds * 1000, 2),
    )
    incoming.append(event)
    recent.appendleft(event)
    return event


def anomaly(point, history):
    """Robust-scaled 3-nearest-neighbor novelty detector over recent clean windows."""
    if len(history) < 18:
        return None
    floors = {"cpu": 5, "rss": 12, "db": 5, "disk": 2}
    scales = {}
    for k, floor in floors.items():
        v = [h[k] for h in history]
        median = statistics.median(v)
        scales[k] = max(floor, 1.4826 * statistics.median(abs(x - median) for x in v))
    nearest = sorted(
        (
            math.dist(
                [point[k] / scales[k] for k in floors],
                [h[k] / scales[k] for k in floors],
            ),
            j,
        )
        for j, h in enumerate(history)
    )[:3]
    delta = {
        k: round(
            (point[k] - statistics.mean(history[j][k] for _, j in nearest)) / scales[k],
            2,
        )
        for k in floors
    }
    return dict(
        score=round(statistics.mean(d for d, _ in nearest), 2),
        driver=max(delta, key=delta.get),
        delta=delta,
        trained=len(history),
    )


def runtime(history):
    t = time.monotonic()
    with engine.connect() as c:
        c.execute(sa.text("SELECT 1"))
    db_ms = round((time.monotonic() - t) * 1000, 2)
    events = list(incoming)
    incoming.clear()
    ms = sorted(e["ms"] for e in events)
    errors = sum(e["code"] >= 500 for e in events)
    point = dict(
        cpu=round(process.cpu_percent(), 2),
        rss=round(process.memory_info().rss / 1048576, 1),
        db=db_ms,
        disk=psutil.disk_usage(tempfile.gettempdir()).percent,
        volume=len(events),
        errors=errors,
        p95=ms[math.ceil(0.95 * len(ms)) - 1] if ms else None,
    )
    for k in ("cpu", "rss", "db", "disk"):
        measure.labels(k).set(point[k])
    model = anomaly(
        point, [h for h in history if not h["bad"] and not h.get("startup")]
    )
    signals = []
    if point["disk"] >= 90:
        signals.append("Filesystem ≥90% full")
    if point["cpu"] >= 90:
        signals.append("Process CPU ≥90% of one core")
    if point["db"] > 250:
        signals.append("Slow database ping")
    if errors >= 2 and errors / len(events) >= 0.05:
        signals.append("HTTP 5xx rate ≥5%")
    if len(ms) >= 5 and point["p95"] > 1500:
        signals.append("Slow HTTP responses")
    if model and model["score"] >= 6 and model["delta"][model["driver"]] >= 4:
        signals.append("Unusual " + model["driver"] + " increase")
    return dict(
        **point,
        model=model,
        bad=bool(signals),
        signal=", ".join(signals) or "Within limits",
        name="Sentinel runtime",
        identity="runtime",
        trace=secrets.token_hex(16),
        ts=now(),
        examples=sorted(
            events, key=lambda x: (x["code"] >= 500, x["ms"]), reverse=True
        )[:3],
    )


def transition(sample, previous, active):
    if (
        not previous
        or previous["identity"] != sample["identity"]
        or sample["ts"] - previous["ts"]
        > 2.5 * (window if sample["identity"] == "runtime" else interval)
    ):
        return None
    if not active and previous["bad"] and sample["bad"]:
        return "Open"
    if active and not previous["bad"] and not sample["bad"]:
        return "Resolved"
    return None


async def notify(case):
    try:
        async with httpx.AsyncClient(timeout=5) as client:
            r = await client.post(
                webhook,
                json={
                    "text": f"Sentinel {case['id']} · {case['name']} · {case['status']} · {case['evidence'][-1]['signal']}"
                },
            )
            r.raise_for_status()
        status = "Alert delivered"
    except httpx.HTTPError:
        status = "Slack delivery failed"
    audit("Operations", status, case["id"])


def analyze(sample):
    if sample["identity"] == "runtime":
        return f"{sample['signal']}. Inspect the correlated requests, process trend and database timing. A symptom alone cannot establish root cause."
    if sample["code"] == 0:
        return (
            sample["signal"]
            + ". Verify DNS, certificate validity and connectivity from an independent location."
        )
    if sample["code"] >= 500:
        return "Upstream returned a server error. Compare application logs and deployment times before intervention."
    if 200 <= sample["code"] < 300:
        return "Latency exceeded its budget. Compare upstream processing and network timing."
    return "Unexpected HTTP status. Verify path, redirects and access policy with the service owner."


def ingest(sample, previous):
    key = sample["identity"] + ":" + sample["name"]
    pointer = get("live_open", key)
    active = get("live_case", pointer["case"]) if pointer else None
    status = transition(sample, previous, active and active["status"] == "Open")
    if not status:
        return
    if status == "Open":
        active = put(
            "live_case",
            dict(
                status=status,
                name=sample["name"],
                evidence=[previous, sample],
                finding=analyze(sample),
            ),
        )
        put("live_open", dict(id=key, case=active["id"]))
    else:
        put(
            "live_case",
            dict(active, status=status, end=now(), verification=[previous, sample]),
        )
    audit("Operations", status + " · " + sample["name"], active["id"])
    if webhook:
        task = asyncio.create_task(notify(get("live_case", active["id"])))
        jobs.add(task)
        task.add_done_callback(jobs.discard)


async def sample_runtime(startup=False):
    global last_success
    history = rows("runtime", 90)
    point = runtime(history)
    if startup:
        point.update(startup=True, signal="Starting collection", bad=False, model=None)
    elif history and not history[0].get("startup"):
        ingest(point, history[0])
    put("runtime", point)
    last_success = now()
    with engine.begin() as c:
        c.execute(
            items.delete().where(
                items.c.kind.in_(["runtime", "external"]) & (items.c.ts < now() - 86400)
            )
        )


async def sample_targets():
    checks = await asyncio.gather(
        *(targets.check(k, v) for k, v in targets.targets.items())
    )
    previous = {x["name"]: x for b in rows("external", 1) for x in b["checks"]}
    for x in checks:
        x.update(ts=now(), trace=secrets.token_hex(16))
        up.labels(x["name"]).set(int(not x["bad"]))
        ingest(x, previous.get(x["name"]))
    put("external", dict(checks=checks))


async def run():
    while True:
        try:
            await asyncio.sleep(window)
            await sample_runtime()

        except Exception:
            log.exception("Live collection failed")


async def probe_loop():
    while targets.targets:
        try:
            await sample_targets()
        except Exception:
            log.exception("External collection failed")
        await asyncio.sleep(interval)


def snapshot():
    return dict(
        history=rows("runtime", 90),
        checks=rows("external", 30),
        cases=rows("live_case", 50),
        logs=list(recent),
        interval=interval,
        targets=list(targets.targets),
        slack=bool(webhook),
        storage=engine.dialect.name,
        provider=provider.name,
        latency=float(os.getenv("MONITOR_LATENCY_MS", "2000")),
    )


async def investigate(case):
    # Do not send target names, request paths or body content to the provider.
    evidence = [
        {
            k: v
            for k, v in x.items()
            if k
            in (
                "ts",
                "trace",
                "code",
                "signal",
                "ms",
                "cpu",
                "rss",
                "disk",
                "db",
                "p95",
                "errors",
                "volume",
            )
        }
        for x in case["evidence"]
    ]
    return await provider.synthesize(evidence, live=True)
