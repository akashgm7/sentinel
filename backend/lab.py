import asyncio
import math
import os
import random
import statistics as stats

import httpx
from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse
from opentelemetry.sdk.trace import TracerProvider
from prometheus_client import Counter, Histogram

from .store import audit, engine, items, now, put, rows

services = {
    "Gateway": ["Auth", "Product", "Order"],
    "Auth": ["Redis"],
    "Product": ["Inventory"],
    "Order": ["Payment", "Notification"],
    "Payment": ["External"],
    "Inventory": ["PostgreSQL"],
    "Notification": ["Redis"],
    "PostgreSQL": [],
    "Redis": [],
    "External": [],
}
# Private simulator fixture. Only public titles and service names leave the control plane.
faults = [
    ("PostgreSQL", "Database pool exhaustion", "checkout refused pool full", 503, 12),
    ("Payment", "Payment service timeout", "processor deadline exceeded", 504, 320),
    ("Product", "Memory pressure", "heap watermark exceeded", 503, 68),
    ("Gateway", "CPU pressure", "scheduler saturated", 503, 105),
    ("Auth", "Incorrect configuration", "issuer mismatch", 500, 10),
    ("Order", "Failed deployment", "schema incompatible release v2", 500, 15),
    ("Redis", "Cache unavailability", "cache socket refused", 503, 20),
    ("PostgreSQL", "Slow database query", "statement took over budget", 200, 280),
    ("External", "External API failure", "upstream bad response", 502, 32),
    ("Notification", "Queue backlog", "consumer lag rising", 429, 70),
    ("Auth", "Expired credential", "token expired", 401, 11),
    ("Order", "Cascading failure", "downstream circuit open", 502, 95),
]
lab = FastAPI()
tracer = TracerProvider().get_tracer("lab")
count = Counter("sandbox_requests", "Probe results", ["service", "code"])
latency = Histogram("sandbox_seconds", "Probe duration", ["service"])
threshold = float(os.getenv("LATENCY_MS", "180"))


def effects():
    out = {}
    for f in rows("fault"):
        if f["enabled"]:
            s, _, msg, code, ms = faults[f["index"]]
            out[s] = (msg, code, ms)
            if f["index"] == 11:
                out["Gateway"] = ("order dependency unavailable", 503, 50)
    return out


active = {}


@lab.get("/{service}")
async def handle(service: str):
    if service not in services:
        raise HTTPException(404)
    msg, code, ms = active.get(
        service, ("request completed", 200, random.randint(5, 24))
    )
    await asyncio.sleep(ms / 1000)
    return JSONResponse(
        dict(
            message=msg,
            cpu=97 if "scheduler" in msg else 22,
            memory=96 if "heap" in msg else 38,
            pool=100 if "checkout" in msg else 24,
            queue=840 if "consumer" in msg else 0,
            version="v2" if "schema" in msg else "v1",
        ),
        status_code=code,
    )


async def sample():
    global active
    active = effects()
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=lab), base_url="http://lab"
    ) as client:

        async def probe(s):
            with tracer.start_as_current_span(s) as span:
                t = now()
                r = await client.get("/" + s)
                ms = round((now() - t) * 1000, 2)
                count.labels(s, r.status_code).inc()
                latency.labels(s).observe(ms / 1000)
                return dict(
                    service=s,
                    ts=t,
                    trace="%032x" % span.get_span_context().trace_id,
                    ms=ms,
                    code=r.status_code,
                    **r.json(),
                )

        return await asyncio.gather(*map(probe, services))


def detect(x, base):
    avg = stats.mean(base or [15])
    sd = max(stats.pstdev(base or [15]), 1)
    z = (x["ms"] - avg) / sd
    return dict(
        bad=x["code"] >= 400
        or x["ms"] > threshold
        or (len(base) >= 5 and z > 5 and x["ms"] > 80),
        avg=round(avg, 2),
        sd=round(sd, 2),
        z=round(z, 1),
        change=round(100 * (x["ms"] / max(avg, 0.01) - 1)),
    )


def metrics(logs):
    values = sorted(x["ms"] for x in logs)

    def pct(p):
        return values[math.ceil(len(values) * p) - 1] if values else 0

    return dict(
        volume=len(values),
        p50=pct(0.5),
        p95=pct(0.95),
        p99=pct(0.99),
        errors=sum(x["code"] >= 400 for x in logs),
    )


lock = asyncio.Lock()
closed = ["Resolved", "Stopped"]


async def monitor():
    history = rows("batch", 30)
    batch = await sample()
    for x in batch:
        x.update(
            detect(
                x,
                [
                    p["ms"]
                    for b in history
                    for p in b["logs"]
                    if p["service"] == x["service"] and not p["bad"]
                ],
            )
        )
    put("batch", dict(logs=batch))
    with engine.begin() as c:
        c.execute(
            items.delete().where(
                (items.c.kind.in_(["batch", "session"])) & (items.c.ts < now() - 3600)
            )
        )
    existing = rows("incident", 10000)
    for f in rows("fault"):
        if not f["enabled"] or any(i["id"] == f["id"] for i in existing):
            continue
        affected = [x for x in batch if x["service"] in f["targets"]]
        if any(x["bad"] for x in affected):
            i = put(
                "incident",
                dict(
                    id=f["id"],
                    service=f["targets"][0],
                    severity=f["severity"],
                    start=f["ts"],
                    status="Detected",
                    evidence=affected,
                    events=[],
                ),
            )
            audit("Monitor", "Anomaly detected", i["id"])
    return batch
