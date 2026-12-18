import asyncio
from datetime import timedelta
from typing import TypedDict

from langgraph.graph import END, START, StateGraph
from mcp.server.fastmcp import FastMCP
from mcp.shared.memory import create_connected_server_and_client_session

from .knowledge import query_for, rank, search, tokens
from .lab import metrics, services
from .provider import synthesize
from .store import audit, get, now, put, rows

tools = FastMCP("Sentinel diagnostics")


@tools.tool()
def get_trace_events(incident: str) -> dict[str, object]:
    return dict(logs=get("incident", incident)["evidence"])


@tools.tool()
def search_runbooks(query: str) -> dict[str, object]:
    return dict(matches=search(query))


@tools.tool()
def get_dependency_graph() -> dict[str, object]:
    return services


@tools.tool()
def get_service_metrics(service: str) -> dict[str, object]:
    return metrics(
        [x for b in rows("batch", 30) for x in b["logs"] if x["service"] == service]
    )


class State(TypedDict, total=False):
    id: str
    logs: list
    matches: list
    causes: list
    verified: bool
    model: dict
    stats: dict


def save(id, node, text, **extra):
    i = get("incident", id)
    if i["status"] != "Running":
        raise asyncio.CancelledError
    e = audit(node, text, id)
    i["events"].append(e)
    put("incident", dict(i, **extra))


async def call(id, name, **args):
    async with create_connected_server_and_client_session(
        tools, read_timeout_seconds=timedelta(seconds=4)
    ) as client:
        result = await client.call_tool(name, args)
        if result.isError:
            raise ValueError
        save(id, "MCP", name)
        return result.structuredContent


async def triage(s):
    logs = (await call(s["id"], "get_trace_events", incident=s["id"]))["logs"]
    save(
        s["id"],
        "Triage",
        f"Inspect {logs[0]['service']} and {', '.join(services[logs[0]['service']]) or 'local resources'}",
    )
    return dict(logs=logs)


async def logs(s):
    x = s["logs"][0]
    save(s["id"], "Log analysis", f"{x['code']} · {x['message']} · {x['trace']}")
    return {}


async def health(s):
    x = s["logs"][0]
    stats = await call(s["id"], "get_service_metrics", service=x["service"])
    save(
        s["id"],
        "Metrics",
        f"{x['ms']} ms vs {x['avg']} ms baseline · z {x['z']} · p95 {stats['p95']} ms",
    )
    if x["service"] == "PostgreSQL":
        save(s["id"], "Database", f"Connection pool {x['pool']}% · {x['ms']} ms")
    if x["version"] != "v1" or x["service"] == "Auth":
        save(s["id"], "Deployment", f"Release {x['version']} · {x['message']}")
    return dict(stats=stats)


async def knowledge(s):
    hits = (await call(s["id"], "search_runbooks", query=query_for(s["logs"])))[
        "matches"
    ]
    save(s["id"], "Retrieval", f"{len(hits)} indexed passages", matches=hits)
    return dict(matches=hits)


async def diagnose(s):
    causes = rank(s["logs"])
    context = [d for d in s["matches"] if d["kind"] == "Runbook"]
    for cause in causes:
        doc = next((d for d in context if d["title"] == cause["cause"]), None)
        if doc:
            cause["citation"] = (
                f"{doc['title']} v{doc['version']} · offset {doc['offset']}"
            )
    model = await synthesize(s["logs"], context)
    save(
        s["id"],
        "Root cause",
        ", ".join(c["cause"] for c in causes) or "Insufficient evidence",
        causes=causes,
        model=model,
    )
    return dict(causes=causes, model=model)


async def verify(s):
    ok = len(s["causes"]) == 1 and any(
        x["trace"] == s["causes"][0]["trace"]
        and s["causes"][0]["signal"] in " ".join(tokens(x["message"]))
        for x in s["logs"]
    )
    save(
        s["id"],
        "Verification",
        "Trace and signal verified" if ok else "Insufficient evidence",
        **({} if ok else dict(status="Inconclusive")),
    )
    return dict(verified=ok)


async def plan(s):
    save(
        s["id"],
        "Remediation",
        s["causes"][0]["action"],
        status="Pending",
        expires=now() + 900,
    )
    return {}


g = StateGraph(State)
for node in [triage, logs, health, knowledge, diagnose, verify, plan]:
    g.add_node(node)
g.add_edge(START, "triage")
for node in ["logs", "health", "knowledge"]:
    g.add_edge("triage", node)
g.add_edge(["logs", "health", "knowledge"], "diagnose")
g.add_edge("diagnose", "verify")
g.add_conditional_edges("verify", lambda s: "plan" if s["verified"] else END)
g.add_edge("plan", END)
graph = g.compile()


async def investigate(id):
    try:
        await asyncio.wait_for(graph.ainvoke(dict(id=id), {"recursion_limit": 10}), 25)
    except Exception as exc:
        import traceback

        traceback.print_exc()
        if get("incident", id)["status"] == "Running":
            save(id, "Worker", type(exc).__name__, status="Failed")
