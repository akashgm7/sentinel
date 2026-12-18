# SENTINEL
**Autonomous AI Incident Investigation & Recovery Platform**

Sentinel measures its own HTTP traffic, process resources and database timing. The **Operations** page uses rolling nearest-neighbor anomaly detection and threshold checks. Optional integrations monitor authorized HTTPS services, deliver Slack alerts and generate trace-linked AI assessments. A separate sandbox supports failure injection and approval-gated recovery drills.

![Measured operations](screenshots/operations.png)

## Check your running service

Sign in and click **Test live request**. Match the response ID with Incoming requests. Click again to see a different ID. Check [Operations](OPERATIONS.md) for metrics, deployment limits and optional integrations. Existing Render services with automatic deployment disabled need **Manual Deploy → Deploy latest commit**. Free Render storage can reset during a deploy. Export any important incident reports first.

## Training sandbox

![Sandbox telemetry](screenshots/overview.png)
![Payment investigation](screenshots/investigation.png)

## Temporary live demo on Render

[Deploy on Render](https://render.com/deploy?repo=https://github.com/akashgm7/sentinel)

Sign in to Render, grant access to this repository if prompted, and review the Blueprint. It requests one free Docker web service. Choose a unique, strong ENGINEER_PASSWORD in Render and confirm the plan is Free before deploying. If the direct link cannot access the repository, use New → Blueprint in the Render dashboard and select this repository on main. After the service becomes Live, open the URL Render assigns, select Engineer, and enter that password. Use Operations for real measurements. For a separate training exercise open Simulator and click Run Live Incident Demo.

The web address is publicly reachable. Passwordless login is disabled on Render. Keep training data synthetic. The free instance can sleep and SQLite history can disappear on restart or redeployment. Local anomaly detection runs by default. Generative summaries stay off until explicitly configured. Delete the service from Render after the test. Local setup instructions below apply only to the private Docker version.

## Windows 11 quick start
1. Install Docker Desktop with WSL 2 support. Start Docker Desktop in Linux containers mode. Extract the ZIP. Open PowerShell in the folder containing start.ps1.
2. Run the following command. The first build requires Internet access and generates a private .env if absent.

    powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\start.ps1

3. Open http://127.0.0.1:8000 in your local browser. The app serves the production React build and API on one port. Choose Engineer and Enter demo. Use Administrator for document management or reset. Viewer cannot change incidents. Demo role selection is **only for a trusted local machine**. Anyone who can reach the app can select Administrator in this mode.
4. Try [the 90-second demo](DEMO_GUIDE.md). To stop without losing records use the following commands as needed.

    powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\reset-demo.ps1
    powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\stop.ps1

Reset stops active simulations and preserves history. It requires demo access. Stop preserves the PostgreSQL volume. Windows scripts are provided for Docker Desktop and have not been executed on Windows here.

## Linux, macOS and cloud
Use Docker Compose v2 with --wait, OpenSSL and curl. Run from the repository root.

    sh start.sh
    docker compose --profile monitoring up -d --wait
    docker compose --profile monitoring down

On subsequent runs with .env present use docker compose up --build --wait. To make .env manually copy .env.example and set DB_PASSWORD to a unique 48-character random hexadecimal string. Keep it stable for the life of the database. For this managed Linux cloud machine behind an HTTPS proxy, run the following instead of the standard build if certificates are missing in the build image.

    umask 077
    test -f .env || sed "s/^DB_PASSWORD=$/DB_PASSWORD=$(openssl rand -hex 24)/" .env.example > .env
    chmod 644 monitoring/*.yml
    docker compose -f docker-compose.yml -f compose.cloud.yml up --build --wait

The override mounts the host public CA bundle only during installation. The monitoring profile adds Prometheus on loopback port 9090 and Grafana on 3000. Grafana uses admin and the generated DB_PASSWORD on first boot. Use Explore → Sentinel → rate(sandbox_requests_total[1m]). No prebuilt dashboard is installed. Run sh stop.sh for the base stack. For a port collision change only the host port in Compose and use docker compose up --build --wait directly. Inspect docker compose ps and docker compose logs --tail 50 app db when health checks fail. Never delete the database volume to troubleshoot credentials.

## Lite development and verification
The Linux lock targets Python 3.12. Use Node 24, npm, uv, and Chromium. Windows users can run these commands under Ubuntu in WSL. There is no local Redis dependency. The Redis and PostgreSQL nodes in the lab are simulations independent of the persistence database.

    uv venv --python 3.12
    uv pip sync requirements.txt
    source .venv/bin/activate
    npm --prefix frontend ci
    npm --prefix frontend run build
    uvicorn backend.main:app --host 127.0.0.1 --port 8010

This starts SQLite with the same application at http://127.0.0.1:8010. Rebuild after UI edits. From a second activated shell run the following commands. The browser test creates a demonstration incident and screenshots. Use an idle demo with all faults cleared and the provider offline.

    python -m pytest -q
    ruff check backend tests
    npm --prefix frontend run lint
    npm --prefix frontend test
    python -m backend.benchmark
    python -m playwright install chromium
    BASE_URL=http://127.0.0.1:8010 python tests/browser.py

## Workflow and interfaces
~~~mermaid
flowchart LR
  Browser -->|REST + WebSocket| FastAPI
  FastAPI --> Lab[Ten ASGI service handlers]
  Lab --> Detector --> Records[(SQLite or PostgreSQL)]
  Records --> Graph[LangGraph]
  Graph --> MCP[In-memory MCP tools]
  MCP --> Index[Hybrid runbook retrieval]
  Graph --> Summary[Optional provider summary]
  Graph --> Review[Human decision]
  Review -->|approved| Sandbox --> Probes --> Records
  FastAPI --> Reports[PDF / Markdown / JSON]
~~~

API reference at /docs. Send X-Sentinel header with value 1 on POST and retain the HttpOnly cookie from POST /api/v1/login with JSON {"role":"Engineer"}. GET /api/v1/state supplies the dashboard. POST /api/v1/inject with {"index":1} returns an incident ID. POST /api/v1/incidents/{id}/investigate with {}. Approval requires the exact proposed action and expires timestamp. WebSocket /stream signals updates and the client refreshes state. /health checks monitor freshness and /metrics exposes Prometheus samples.

## Model configuration
Default PROVIDER=offline. Configure in .env for Compose or export server environment variables for Lite, then restart. Select gemini, ollama or openai and set MODEL to an actual supported model ID. For hosted providers set MODEL_KEY privately. For a compatible endpoint set MODEL_URL to its HTTPS OpenAI-compatible base including the version path. Gemini uses its OpenAI compatibility endpoint. For Ollama use Lite on the same host with Ollama running on loopback port 11434 and a pulled model supporting JSON. The container's loopback does not reach your host. MAX_TOKENS caps output and USD_PER_MILLION is a blended estimate. Test provider in Settings as Administrator only when authorized to incur usage. Calls can transmit sandbox evidence and seeded runbooks. Live summaries must cite a known trace. Rules control diagnosis and action eligibility in every mode. Provider failures show a fallback warning. No live inference was verified.

## Evidence and scope
See [architecture](ARCHITECTURE.md), [security](SECURITY.md), [tests](TEST_REPORT.md), [benchmark](BENCHMARKS.md), [acceptance](PROJECT_STATUS.md), [interview](INTERVIEW_GUIDE.md), and [résumé](RESUME_PROJECT.md). This is a single-worker monitor with a training lab. Future work includes trained semantic embeddings, durable worker leases, independent evaluation data, provider comparisons, credential rotation, and broader UI controls.
