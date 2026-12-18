# Operating Sentinel

## Prove a measurement is live

Open **Operations** after signing in. Press **Test live request**. The browser times an authenticated GET to /api/v1/operations/check, which reads the newest database sample. Its JSON trace ID matches the X-Request-ID header and the entry under Incoming requests. Repeat to see a fresh ID. The next sample includes these requests. In a separate tab compare the logs. No faults are injected by this check.

The process sampler runs every ten seconds while the server is awake. WebSocket revision messages trigger refreshes with a five-second polling fallback. The Live badge describes the connection. Check the sample timestamp and stale warning separately. The dashboard shows up to 90 sampling windows. The server retains raw windows for 24 hours, recent request metadata in a 50-entry memory buffer and incident evidence until database removal. A window includes at most the latest 10,000 responses.

- CPU reflects this Python process, where 100% equals one logical core. Memory is resident process memory. Disk is utilization of the temporary directory's filesystem. These readings do not represent a cloud account quota or the entire cluster.
- HTTP p95 measures server time through response headers. It includes dashboard polling, assets, health checks and API calls passing the request guard. It excludes WebSocket messages and the in-process training probes. An empty window has no latency value.
- The database signal times a pooled SELECT 1. The interactive test measures a separate database read. Process load includes any training work running alongside normal traffic.
- Overview, Infrastructure, Simulator, Investigation and the other sandbox pages describe training scenarios. They do not execute changes on monitored services.

## Detection

The first measurement after startup is displayed but excluded from alert decisions and training. With at least 18 clean windows the detector fits a rolling three-nearest-neighbors baseline over CPU, RSS, disk and database latency. It scales each feature by median absolute deviation with minimum scales of 5 CPU points, 12 MiB, 2 disk points and 5 ms respectively. It flags mean neighbor distance ≥6 with an upward deviation ≥4 scaled units. The score measures distance, not a probability or proof of root cause. Workload changes can produce false positives. This local model requires no hosted AI subscription.

Fixed signals are active before training finishes. They include process CPU ≥90%, disk ≥90%, database time above 250 ms, at least two 5xx errors at a rate ≥5%, or at least five responses with p95 above 1.5 seconds. Two consecutive bad windows for a monitored resource open one case. Two consecutive healthy windows verify recovery. A long gap breaks the sequence. A single runtime case can include several symptoms. Evidence includes measurements and up to three example requests per window. Operators remediate the actual service independently. Live cases never authorize a restart or infrastructure modification.

## Optional integrations

Configure in the server environment and restart. Store secrets in the hosting provider's settings. Keep passwords, tokens, request bodies and query strings out of targets.

| Setting | Use |
|---|---|
| MONITOR_TARGETS | Optional JSON object such as `{"shop":"https://shop.example.com/health"}`. Replace the example with an authorized service. Empty by default. |
| MONITOR_INTERVAL | Seconds between probe batches, default 30, bounded to 10–300. |
| MONITOR_LATENCY_MS | Maximum time to the HTTP status line, default 2000 ms. |
| SLACK_WEBHOOK_URL | Optional incoming webhook for a channel you control. Sends case ID, service alias, state and signal on transitions. Check Audit for delivery status. No reliable queue or retries. |
| DATABASE_URL | A persistent PostgreSQL database with pgvector support. Use TLS and scoped credentials. Provision the vector extension before first use if the app role lacks permission. An empty DB initializes users from password environment variables. Existing data is not copied automatically. |
| PROVIDER, MODEL, MODEL_KEY | Optional generative investigation. Configure an approved provider and model as detailed in README. Leave PROVIDER=offline for local detection without model calls. |

Probes support up to ten public HTTPS endpoints on port 443 with a five-second deadline. The collector rejects non-public DNS answers and pins the selected address while validating TLS for the original host. It reads the HTTP/1.x status line without following redirects. Only timely 2xx responses count as healthy. It never accepts a browser-supplied destination. Probe aliases appear in Prometheus labels. Restrict outbound traffic at the network boundary as well.

Live AI assessment is opt-in for authenticated operators on an existing case. Only timestamped numeric measurements, generated signal names, response codes and trace IDs are sent. The returned summary, hypothesis and next check must cite a supplied sample. The server caches a successful response on the incident. This is advisory. A matching ID cannot guarantee factual accuracy. Model calls may cost money. The same provider configuration also enables optional summaries for sandbox investigations.

## Deployment limits

Run one worker and one replica. Idle free Render services stop collecting. SQLite data on the free instance is ephemeral. Before deploying over an existing instance preserve important reports and plan durable storage. For uptime monitoring use an always-on worker plus an independent external watchdog against /health. A process cannot report its own death, network isolation or complete database outage reliably. Render metrics require an authenticated session. Local Compose retains its internal Prometheus scrape. The system is intended for a controlled operator environment and has no tenant isolation, production on-call guarantees or automatic infrastructure repair.
