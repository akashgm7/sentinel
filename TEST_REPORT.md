# Verification record

Linux cloud machine, Python 3.12.14, Node 24.22.3, Docker Compose 2.40.3 and system Chromium. All executions used offline mode. Commands assume an activated environment and repository root.

| Check | Observed outcome |
|---|---|
| python -m pytest -q | 8 passed, 0 failed, 0 skipped in 9.42 s |
| ruff check backend tests | Passed |
| npm --prefix frontend test | 2 passed, 0 failed, 0 skipped |
| npm --prefix frontend run build | TypeScript and Vite passed. Nonfatal module directive and bundle warnings |
| npm --prefix frontend run lint | ESLint passed |
| npm --prefix frontend audit | No reported advisories at time of check. Python advisory scan unverified |
| python tests/browser.py | Chromium passed on Compose, no captured console errors. Lite also passed during development |
| python tests/restart_compose.py | Explicit app restart observed polling, reconnect and identical report URL with valid PDF |
| docker compose --profile monitoring config -q | Valid |
| Docker build with compose.cloud.yml | Passed. PostgreSQL healthy, vector extension and 30 embeddings verified |
| Monitoring | Grafana health returned database ok. Prometheus sentinel target up=1 |
| python -m backend.benchmark | 60 fixtures completed, see BENCHMARKS.md |

The API loop covers all 12 scenarios, invalid and replayed approvals, PDF signatures and persistence. Other tests cover role denial, malformed inputs, rejection, logout, concurrent faults, reset, empty search, unsupported evidence, provider errors and failed verification. The browser script signs in, simulates a payment timeout, inspects evidence, starts diagnosis, approves, verifies resolution, downloads a PDF, inspects audit, exercises navigation, runs evaluation and checks overview width at 390, 768, 1366 and 1920 pixels. Screenshots are from a 1440 × 900 viewport.

## Debugging record
- The read-only home cache blocked installation. Project setup uses writable temporary caches.
- MCP returned no structured content until output mappings were typed. The workflow regression passed after correction.
- React Flow rejected an obsolete color property. A dark class restored the TypeScript build.
- The browser initially missed a nested label. The locator now matches its text. A favicon request also produced a 404. The HTML now supplies a data icon.
- Punctuation and healthy log distractors caused benchmark misses. Token normalization and anomaly-focused retrieval resolved the synthetic failures.
- Build containers lacked the managed proxy CA. A read-only BuildKit trust mount restored certificate verification.
- Private source permissions blocked the non-root runtime. Image copy ownership and readable monitoring configuration files fixed startup.

## Unverified and partial
Windows scripts, GitHub-hosted CI, database outage handling, hostile PDF resilience, live model quality and billing, and all-page accessibility remain unverified. Browser tests cover Chromium only. No production security or load test was performed. The lab uses in-process routes, synthetic resource counters, feature hashing and fixed signatures. No learned semantic retrieval or live-provider comparison was evaluated. Reporting, settings, agent analytics and log exploration have fewer controls than the full brief. Graph events are persisted but interrupted runs need manual retry. Only four read-only MCP tools are registered. Recovery is exclusively a backend operation.

## Self-monitoring update

The expanded suite ran 11 passing Pytest tests and two passing frontend tests. Ruff, ESLint, TypeScript, the production bundle and hosted-mode TestClient smoke test passed. Chromium exercised Operations and the sandbox payment workflow. A separate browser check matched two unique request IDs in the HTTP response header, dashboard and request log. The live layout fit 1366, 768 and 390 pixel widths. After warm-up the local neighbor detector scored observed process windows.

On a disposable test instance, an injected handler exception generated server errors. The collector opened one case over three consecutive failing windows and resolved it after two healthy windows. Rapidly advancing time windows initially distorted the CPU metric. This HTTP-specific test fixes the CPU input to isolate the error-rate signal. Other checks cover the learning threshold, invalid destinations, role denial, redacted model inputs and rejection of an invented citation. The model transport was mocked. No external model calls, Slack deliveries, live external probes or remote Render rollout were verified.
