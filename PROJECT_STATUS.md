Environment inspected. Empty remote, Python 3.12, Node 24, Chromium and rootless Docker. Chosen single-worker lite architecture with relational event persistence.
Database migration, service probes, fault controls and rolling detector written. Dependencies resolved.
LangGraph, read-only MCP, local retrieval, offline rules and provider adapter implemented.
API and approval gates implemented. Integration loop passed all twelve recoveries and DB restart.
React screens integrated. Initial Chromium pass exercised the full workflow but reported favicon 404. Added favicon and normalized punctuation in signatures after fixture evaluation. Docker packaging in progress.
Docker CA and non-root ownership fixes applied. Compose and pgvector validated with Chromium. SQLite 5 Pytest checks passed including rejection and negative health verification. TypeScript build, Vitest, lint and npm audit passed.

## Acceptance checks

| Criterion | Status | Evidence |
|---|---|---|
| Repository created | PASS | Existing empty Git checkout populated |
| Dependencies installed or reproducibly specified | PASS | requirements.txt and package-lock.json installed |
| Backend implemented | PASS | FastAPI health and test suite |
| Frontend implemented | PASS | Connected React application and screenshots |
| Database migrations implemented | PASS | Initial Alembic schema bootstrap exercised on SQLite and PostgreSQL |
| Seed data implemented | PASS | 30 indexed documents and three roles |
| Simulation environment implemented | PASS | Ten ASGI routes |
| All 12 incident scenarios implemented | PASS | test_workflow loop |
| Monitoring receives real sandbox telemetry | PASS | HTTP 504 and measured delay in Chromium |
| Investigation graph implemented | PASS | LangGraph reaches Pending for each scenario |
| MCP tools connected | PASS | Trace, metrics and retrieval client calls |
| RAG pipeline implemented | PASS | Offline hybrid retrieval and matching source citation. Live generation unverified |
| Offline demonstration works | PASS | Browser flow |
| Human approval workflow works | PASS | Approval, rejection, replay and viewer tests |
| Recovery verification works | PASS | Two probes and negative test |
| Incident reports are downloadable | PASS | Browser PDF and restart test |
| Evaluation dataset contains at least 50 cases | PASS | 60 fixtures |
| Benchmark methodology documented | PASS | BENCHMARKS.md |
| Authentication works | PASS | Demo session, invalid password and logout checks |
| Role permissions enforced | PASS | Viewer and operator denials |
| Automated tests executed | PASS | TEST_REPORT.md |
| Frontend production build checked | PASS | npm run build |
| Backend validation checked | PASS | Ruff and Pytest |
| Browser console inspected | PASS | No final console errors |
| Docker configuration validated | PASS | Base stack and monitoring profile started |
| Documentation completed | PASS | README and supporting guides |
| Known limitations documented | PASS | TEST_REPORT.md and SECURITY.md |
| Project packaged for download | PASS | ZIP CRC and selected source bytes verified |

## Self-monitoring release

- PASS — Measured process and database samples, request latency, correlation, learned anomaly scores and separate live incident lifecycle.
- PASS — Chromium Operations screen and authenticated test requests, sandbox regression, hosted-mode smoke, 11 backend and 2 frontend tests.
- NOT VERIFIED — Cloud model responses, Slack delivery, authorized external probes, durable hosted PostgreSQL and deployment on the user's Render account. See OPERATIONS.md.
