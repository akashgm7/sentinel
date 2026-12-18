# Interview guide

## System design
1. **Why a single application?** One process keeps demo startup predictable and removes network dependencies for core workflows.
2. **What is measured?** HTTP response status, elapsed request time and request counts come from actual in-process probes.
3. **What is simulated?** CPU, memory, pool, cache and queue behavior, the dependency graph and the business services.
4. **Why FastAPI?** Typed request contracts, async endpoints, OpenAPI and WebSockets share one runtime.
5. **Why React Query?** It manages refreshed API snapshots and a polling fallback.
6. **Why serve the UI from the backend?** One origin simplifies cookies and avoids cross-origin API configuration.
7. **Why SQLite?** A local file keeps the offline workflow independent of Docker.
8. **Why PostgreSQL?** Compose exercises persistent networked storage and server-side vector distance.
9. **How does schema initialization work?** An idempotent startup check uses Alembic operations for the records table and creates vector storage on PostgreSQL.
10. **What is the JSON trade-off?** Flexible record shapes simplify iteration but reduce database constraints and analytical query efficiency.

## Monitoring
11. **How are faults bounded?** The API selects an enumerated fixture with fixed response behavior. No host stress operations exist.
12. **How is a slow success detected?** Latency can trip an absolute or rolling threshold independently of HTTP status.
13. **Why exclude unhealthy baseline samples?** A prolonged fault could otherwise teach the baseline to treat failure as normal.
14. **How is zero variance handled?** The standard deviation denominator has a one-millisecond floor.
15. **How is p95 calculated?** Sort the observations and take the nearest rank at or above 95 percent.
16. **How are duplicates avoided?** An existing incident suppresses new alerts for that simulation ID.
17. **What does a trace prove?** A particular request was observed. It does not prove a downstream cause.
18. **What does Prometheus collect?** Request counters by service and code plus latency histograms.
19. **Why can availability lag after recovery?** It includes earlier failed requests in the selected window.
20. **How is the monitor checked?** Health requires a running task and a recent persisted batch.

## Investigation
21. **Why LangGraph?** Typed state, parallel branches and conditional termination make the decision path inspectable.
22. **How do nodes communicate?** Each returns a partial state update, with different keys for parallel results.
23. **What runs concurrently?** Log analysis, service metrics and document lookup start after triage.
24. **What bounds execution?** A 25-second graph deadline, recursion cap, MCP read timeout and provider limits.
25. **How is the answer hidden?** The graph receives an incident ID and observations. The scenario index stays in a separate fault record.
26. **What is MCP doing here?** An SDK client calls typed diagnostic tools over in-memory protocol streams.
27. **Why keep recovery outside MCP?** A diagnostic tool call cannot acquire mutation authority.
28. **How does retrieval work?** Query anomalous messages, rank chunks by cosine similarity and token coverage, then return excerpts with offsets and versions.
29. **What are the embeddings?** Normalized token counts hashed into 256 dimensions. They have collisions and limited synonym awareness.
30. **Why chunk documents?** Bounded passages constrain context size and locate evidence within longer text.
31. **How are hallucinations reduced?** An optional summary must parse and cite an observed trace. Recovery relies on separate validated rules.
32. **Can a valid trace accompany a wrong summary?** Yes. The trace check alone cannot prove every statement.
33. **How are uploaded instructions handled?** Uploads are searchable data. Only seeded runbook passages enter live model context.
34. **How do you limit spend?** Default to offline execution, cap output tokens and allow only one additional attempt on selected transient statuses.
35. **What happens if a provider fails?** The UI receives an explicit fallback state and rules can still produce a proposal.

## Recovery and operations
36. **When does the workflow abstain?** Zero or multiple matching signatures prevent an approval proposal.
37. **What binds approval?** The authorized role submits the incident-specific action and exact unexpired proposal timestamp.
38. **How is duplicate execution blocked?** A process lock serializes mutations and the state leaves Pending before execution.
39. **What happens on rejection?** The simulation continues and a new investigation is needed before approval.
40. **What if a verification probe fails?** The fault is re-enabled and the incident records a failed outcome.
41. **Why verify twice?** A second probe reduces the chance that a single transient healthy response closes the case.
42. **How does WebSocket recovery work?** The client polls while disconnected, reconnects after a delay and refreshes state on revision changes.
43. **How are passwords stored?** Users receive Argon2 hashes on initial setup. Demo access bypasses passwords by design.
44. **How would you scale the system?** Use a leader for scheduling, durable task leases, transactional incident updates and a shared event bus.
45. **How would you reduce latency?** Stream deltas, reuse protocol sessions, batch database reads and index retrieval candidates.
46. **What was an integration failure?** Untyped dictionary tool outputs lacked structured content. Explicit typed mappings fixed the client contract.
47. **What did evaluation expose?** Hyphens broke exact matches and healthy distractors reduced retrieval recall.
48. **Why avoid claiming production accuracy?** Regression cases and rules share a controlled vocabulary. A held-out corpus is needed.
49. **How was persistence tested?** Restart the Compose application, wait for the WebSocket and fetch the same PDF through the existing session.
50. **What would block production deployment?** Demo authentication, single-worker locking, limited parsing isolation, simulated infrastructure and absence of production-grade orchestration.
