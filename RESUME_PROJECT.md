# Sentinel | Reliability engineering lab

A local incident investigation console with trace-backed diagnostics and approval-gated sandbox recovery.

- Built a FastAPI and React application measuring ten in-process service routes across twelve controlled failure scenarios.
- Orchestrated parallel diagnostic branches with LangGraph, read-only MCP tools and hybrid retrieval over 20 runbooks and ten training retrospectives.
- Tested all twelve recovery paths with Pytest and verified a payment incident, approval and PDF download in Chromium.

Skills include Python, TypeScript, SQLAlchemy, PostgreSQL, pgvector, SQLite, Docker Compose, OpenTelemetry, Prometheus, Grafana, Playwright and LangGraph.

## 30 seconds
I built a sandbox for practicing incident response. A payment timeout produces a measured HTTP failure. A graph gathers logs, metrics and runbooks, then checks that the recommended action has a supporting trace. A human approves the change. Two successful probes are required before resolution.

## 60 seconds
The important part of Sentinel is the separation between evidence and control. I change a simulated service handler and let monitoring discover the symptom. The diagnostic graph sees trace evidence without the scenario label. It fans out to metrics, logs and retrieval. A deterministic rule proposes a cause, and an optional model can add a structured summary. Only the backend can act, after checking the operator, incident and proposal expiry. I tested every scenario and forced a failed recovery to verify that the system would keep the incident open. For a live demo I use offline rules so no API key or inference budget is needed.

## Two minutes
I designed Sentinel around a question an on-call engineer faces. What evidence is strong enough to justify an intervention? The lab models ten services in one process. HTTPX sends real ASGI requests so the measured status and duration change when a handler delays or fails. Monitoring computes rolling baselines and rejects duplicate alerts for the same fault. PostgreSQL or SQLite holds the resulting evidence.

A LangGraph workflow reads observations through an internal MCP session. Independent branches inspect logs, metrics and runbooks. Hybrid retrieval uses token coverage and normalized feature vectors. I kept recovery authority out of the model and the MCP server. The rules need a trace-backed signature. A missing or ambiguous result cannot generate an actionable proposal. The operator reviews a time-limited action and the server performs two fresh health checks. Approval alone cannot close the incident.

Testing exposed two different failure modes. Punctuation broke exact signature matching, and irrelevant healthy messages could dominate retrieval. Normalizing tokens and selecting anomalous messages fixed the fixture regressions. The examples are synthetic, so my next step would be to evaluate independent incident narratives. For shared production use I would also separate database roles, move workers into durable queues and require a transactional claim before execution. The present architecture intentionally targets a private single-worker demonstration.
