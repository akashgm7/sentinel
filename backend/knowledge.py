import math
import re

from .store import delete, digest, engine, put, rows, sa

# Diagnostic rules are independent of the simulation scenario identifier.
rules = [
    (
        "pool full",
        "Connection starvation",
        "Reset connection utilization",
        "Inspect checked-out sessions and bound worker concurrency.",
    ),
    (
        "processor deadline",
        "Payment processor timeout",
        "Reset processor delay",
        "Compare provider latency with client deadlines and cap retries.",
    ),
    (
        "heap watermark",
        "High memory pressure",
        "Restore memory baseline",
        "Check retained objects and limit response buffers.",
    ),
    (
        "scheduler saturated",
        "CPU saturation",
        "Restore compute baseline",
        "Profile expensive routes and apply admission control.",
    ),
    (
        "issuer mismatch",
        "Invalid issuer configuration",
        "Restore configuration",
        "Validate issuer against the trusted staging configuration.",
    ),
    (
        "schema incompatible",
        "Incompatible deployment",
        "Roll back release",
        "Check migrations for backward compatibility before deploying.",
    ),
    (
        "cache socket",
        "Cache unavailable",
        "Restore cache listener",
        "Check endpoint readiness and exercise fallback reads.",
    ),
    (
        "statement took",
        "Slow SQL query",
        "Reset query delay",
        "Review query plans and index selectivity.",
    ),
    (
        "upstream bad",
        "External dependency failure",
        "Restore dependency",
        "Check upstream health before closing the circuit breaker.",
    ),
    (
        "consumer lag",
        "Queue backlog",
        "Resume consumer",
        "Measure drain rate and bound batch size.",
    ),
    (
        "token expired",
        "Expired service credential",
        "Restore sandbox credential",
        "Schedule rotation before expiry and check clock skew.",
    ),
    (
        "downstream circuit",
        "Cascading dependency failure",
        "Restore dependency chain",
        "Trace failing downstream calls before restarting the gateway.",
    ),
]


def tokens(t):
    return re.findall("[a-z0-9]+", t.lower())


def embed(text):
    v = [0] * 256
    for w in tokens(text):
        v[int(digest(w)[:4], 16) % 256] += 1
    length = math.sqrt(sum(x * x for x in v)) or 1
    return [x / length for x in v]


def index(doc):
    doc["chunks"] = [
        dict(
            offset=j,
            text=doc["text"][j : j + 850],
            vector=embed(doc["text"][j : j + 850]),
        )
        for j in range(0, len(doc["text"]), 750)
    ]
    put("doc", doc)
    if engine.dialect.name == "postgresql":
        with engine.begin() as c:
            for chunk in doc["chunks"]:
                c.execute(
                    sa.text(
                        "INSERT INTO embeddings VALUES (:id,CAST(:v AS vector)) ON CONFLICT(id) DO UPDATE SET embedding=excluded.embedding"
                    ),
                    dict(
                        id=doc["id"] + ":" + str(chunk["offset"]),
                        v=str(chunk["vector"]),
                    ),
                )


def remove(id):
    if engine.dialect.name == "postgresql":
        with engine.begin() as c:
            c.execute(
                sa.text("DELETE FROM embeddings WHERE id like :p"), dict(p=id + ":%")
            )
    delete("doc", id)


def seed():
    if rows("seed"):
        return
    for j, (pattern, title, action, tip) in enumerate(rules):
        index(
            dict(
                title=title,
                text=f"When logs contain “{pattern}”, confirm request status and trace timing. {tip} After approval: {action}. Repeat two probes and verify normal latency.",
                version=1,
                kind="Runbook",
            )
        )
        if j < 10:
            index(
                dict(
                    title=f"Archive {j + 1:02} · {title}",
                    text=f"Training retrospective · The on-call team correlated {pattern} warnings with a traffic spike. Mitigation: {action}. Follow-up: {tip}",
                    version=1,
                    kind="History",
                )
            )
    for title, tip in zip(
        [
            "Severity",
            "Verification",
            "Latency",
            "Dependency map",
            "Rollback",
            "Trace correlation",
            "Queue safety",
            "Configuration review",
        ],
        [
            "Classify total checkout loss as critical. Escalate to incident command.",
            "Probe twice after recovery. Reopen on renewed errors.",
            "Compare p95 to baseline. Split server time from network delay.",
            "Walk edges from the gateway. Inspect downstream failures first.",
            "Check release compatibility. Canary before restoring traffic.",
            "Join request IDs and timestamps. Exclude unrelated warnings.",
            "Pause new producers before draining. Preserve message order.",
            "Diff environment keys without displaying values. Check issuer and audience.",
        ],
    ):
        index(dict(title=title, text=tip, version=1, kind="Runbook"))
    put("seed", {})


def search(q, kind="", limit=4):
    v = embed(q)
    words = set(tokens(q))
    hits = []
    similarities = {}
    if engine.dialect.name == "postgresql" and words:
        with engine.connect() as c:
            similarities = dict(
                c.execute(
                    sa.text(
                        "SELECT id, 1 - (embedding <=> CAST(:v AS vector)) FROM embeddings"
                    ),
                    {"v": str(v)},
                ).all()
            )
    for d in rows("doc"):
        if kind and d["kind"] != kind:
            continue
        for c in d["chunks"]:
            cosine = similarities.get(d["id"] + ":" + str(c["offset"]))
            if cosine is None:
                cosine = sum(a * b for a, b in zip(c["vector"], v))
            score = 0.6 * cosine + 0.4 * len(
                words.intersection(tokens(c["text"]))
            ) / max(1, len(words))
            if score > 0:
                hits.append(
                    dict(
                        title=d["title"],
                        score=round(score, 3),
                        version=d["version"],
                        offset=c["offset"],
                        excerpt=c["text"][:350],
                        kind=d["kind"],
                    )
                )
    return sorted(hits, key=lambda h: -h["score"])[:limit]


def query_for(logs):
    return " ".join(x["message"] for x in logs if x["bad"]) or logs[0]["message"]


def rank(logs):
    return [
        dict(cause=title, action=action, prevent=tip, trace=x["trace"], signal=p)
        for p, title, action, tip in rules
        for x in logs
        if p in " ".join(tokens(x["message"])) and x["bad"]
    ]
