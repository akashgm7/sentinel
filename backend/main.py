import asyncio
import datetime
import io
import json
import logging
import os
import secrets
import textwrap
import time
from contextlib import asynccontextmanager
from typing import Literal

from fastapi import (
    APIRouter,
    Depends,
    FastAPI,
    HTTPException,
    Request,
    Response,
    UploadFile,
    WebSocket,
    WebSocketDisconnect,
)
from fastapi.staticfiles import StaticFiles
from prometheus_client import generate_latest
from pydantic import BaseModel, Field

from . import knowledge, lab, operations, provider, workflow
from .store import audit, delete, digest, get, hasher, migrate, now, put, rows

logging.getLogger("httpx").setLevel(logging.WARNING)
jobs = {}


def require(condition, code=409):
    if not condition:
        raise HTTPException(code, "Action unavailable or no longer valid")


def launch(id):
    jobs[id] = asyncio.create_task(workflow.investigate(id))
    jobs[id].add_done_callback(
        lambda task: jobs.pop(id, None) if jobs.get(id) == task else None
    )


def stop(f, actor):
    f["enabled"] = False
    put("fault", f)
    i = get("incident", f["id"])
    if i and i["status"] not in lab.closed:
        if i["id"] in jobs:
            jobs[i["id"]].cancel()
        put("incident", dict(i, status="Stopped", end=now()))
    audit(actor, "Simulation stopped", f["id"])


async def tick():
    while True:
        await asyncio.sleep(2)
        async with lab.lock:
            for f in rows("fault"):
                if f["enabled"] and f["until"] and f["until"] < now():
                    stop(f, "Timer")
            await lab.monitor()


@asynccontextmanager
async def lifespan(app):
    migrate()
    knowledge.seed()
    for i in rows("incident", 10000):
        if i["status"] in ["Running", "Verifying"]:
            put("incident", dict(i, status="Failed"))
    await lab.monitor()
    await operations.sample_runtime(startup=True)
    probes = asyncio.create_task(operations.probe_loop())
    collector = asyncio.create_task(operations.run())
    task = asyncio.create_task(tick())
    app.state.worker = task
    yield
    probes.cancel()
    collector.cancel()
    for delivery in list(operations.jobs):
        delivery.cancel()
    task.cancel()
    for j in list(jobs.values()):
        j.cancel()


app = FastAPI(lifespan=lifespan)
api = APIRouter(prefix="/api/v1")


def session(r):
    s = get("session", digest(r.cookies.get("sid", "")))
    return s["role"] if s and now() - s["ts"] < 3600 else ""


def user(r: Request):
    role = session(r)
    require(role, 401)
    return role


def editor(role=Depends(user)):
    require(role != "Viewer", 403)
    return role


def admin(role=Depends(editor)):
    require(role == "Administrator", 403)
    return role


render_host = os.getenv("RENDER_EXTERNAL_HOSTNAME")


@app.middleware("http")
async def guard(request, call_next):
    if request.headers.get("host", "").split(":")[0] not in (
        "localhost",
        "127.0.0.1",
        "testserver",
        "app",
        render_host,
    ):
        return Response(status_code=400)
    if request.method != "GET" and request.headers.get("x-sentinel") != "1":
        return Response(status_code=403)
    if int(request.headers.get("content-length", "0")) > 1100000:
        return Response(status_code=413)
    trace = secrets.token_hex(16)
    request.state.trace = trace
    started = time.monotonic()
    try:
        r = await call_next(request)
    except Exception:
        operations.record(request, 500, started, trace)
        raise
    operations.record(request, r.status_code, started, trace)
    r.headers["X-Request-ID"] = trace
    r.headers["X-Content-Type-Options"] = "nosniff"
    r.headers["X-Frame-Options"] = "DENY"
    r.headers["Cache-Control"] = "no-store"
    return r


@app.get("/health")
def ready():
    require(
        not app.state.worker.done()
        and now() - operations.last_success < 45
        and rows("batch", 1)
        and now() - rows("batch", 1)[0]["ts"] < 15,
        503,
    )
    return {"status": "ok"}


@app.get("/metrics")
def prometheus(request: Request):
    if render_host:
        user(request)
    return Response(generate_latest(), media_type="text/plain")


demo = not render_host and os.getenv("DEMO_LOGIN", "1") == "1"
attempts = {}


class Login(BaseModel):
    role: Literal["Administrator", "Engineer", "Viewer"]
    password: str = Field(default="", max_length=256)


@api.post("/login")
async def login(body: Login, r: Request, response: Response):
    ip = r.client.host
    attempts[ip] = [t for t in attempts.get(ip, []) if t > now() - 60]
    require(len(attempts[ip]) < 10, 429)
    if not (demo and not body.password):
        try:
            hasher.verify(get("user", body.role)["password"], body.password)
        except Exception:
            audit(body.role, "Login failed")
            attempts[ip].append(now())
            raise HTTPException(401, "Invalid credentials")
    token = secrets.token_urlsafe()
    put("session", dict(id=digest(token), role=body.role))
    response.set_cookie(
        "sid",
        token,
        httponly=True,
        samesite="strict",
        max_age=3600,
        secure=bool(render_host) or r.url.scheme == "https",
    )
    audit(body.role, "Signed in")
    return body.role


@api.post("/logout")
async def logout(r: Request, response: Response, role=Depends(user)):
    delete("session", digest(r.cookies["sid"]))
    response.delete_cookie("sid")
    audit(role, "Signed out")


@api.get("/state")
def state(r: Request):
    role = session(r)
    if not role:
        return dict(demo=demo)
    return dict(
        role=role,
        demo=demo,
        services=lab.services,
        scenarios=[f[:2] for f in lab.faults],
        batches=rows("batch", 60),
        incidents=rows("incident", 100),
        audit=rows("audit", 300),
        docs=[{k: v for k, v in d.items() if k != "chunks"} for d in rows("doc", 100)],
        runs=rows("run", 20),
        provider=provider.name,
        model=provider.model,
        budget=provider.budget,
        threshold=lab.threshold,
        tools=[x.name for x in asyncio.run(workflow.tools.list_tools())],
    )


@app.websocket("/stream")
async def stream(ws: WebSocket):
    if ws.headers.get("origin", "").split("://")[-1] != ws.headers[
        "host"
    ] or not session(ws):
        return await ws.close()
    await ws.accept()
    last = ""
    try:
        while session(ws):
            if ws.query_params.get("view") == "operations":
                key = str(operations.last_success)
            else:
                key = rows("audit", 1)[0]["id"] + rows("batch", 1)[0]["id"]
            if key != last:
                await ws.send_json({"revision": key})
                last = key
            try:
                message = await asyncio.wait_for(ws.receive(), timeout=1)
                if message["type"] == "websocket.disconnect":
                    return
            except TimeoutError:
                pass
        await ws.close()
    except WebSocketDisconnect:
        return


class Injection(BaseModel):
    index: int = Field(ge=0, le=11)
    severity: Literal["Critical", "High", "Medium"] = "High"
    duration: int = Field(default=0, ge=0, le=3600)


@api.post("/inject")
async def inject(body: Injection, role=Depends(editor)):
    async with lab.lock:
        targets = [lab.faults[body.index][0]] + (
            ["Gateway"] if body.index == 11 else []
        )
        require(
            not any(
                f["enabled"] and set(targets).intersection(f["targets"])
                for f in rows("fault")
            )
        )
        f = put(
            "fault",
            dict(
                **body.model_dump(),
                targets=targets,
                enabled=True,
                until=now() + body.duration if body.duration else 0,
            ),
        )
        audit(role, "Simulation started", f["id"])
        await lab.monitor()
        return f["id"]


@api.post("/reset")
async def reset(role=Depends(admin)):
    async with lab.lock:
        for f in rows("fault"):
            if f["enabled"]:
                stop(f, role)
        await lab.monitor()


class Decision(BaseModel):
    action: str = ""
    expires: float = 0


@api.post("/incidents/{id}/{command}")
async def change(
    id: str,
    command: Literal[
        "investigate", "cancel", "approve", "reject", "stop", "report", "replay"
    ],
    body: Decision,
    role=Depends(editor),
):
    f = get("fault", id)
    require(f, 404)
    if command == "replay":
        return await inject(Injection(**f), role)
    async with lab.lock:
        i = get("incident", id)
        require(i, 404)
        status = i["status"]
        if command == "report":
            require(status in lab.closed)
            report = dict(
                incident=i,
                timeline=[
                    a for a in reversed(rows("audit", 10000)) if a["incident"] == id
                ],
            )
            put("report", dict(id=id, content=report))
            put("incident", dict(i, report=True))
            audit("Reporting", "Report generated by " + role, id)
            return
        require(status not in lab.closed)
        if command == "stop":
            return stop(f, role)
        if command == "cancel":
            require(status == "Running")
            jobs[id].cancel()
            put("incident", dict(i, status="Cancelled"))
        elif command == "investigate":
            require(
                status != "Running" and (status != "Pending" or now() > i["expires"])
            )
            put("incident", dict(i, status="Running", events=[], causes=[], matches=[]))
            launch(id)
        else:
            require(
                status == "Pending"
                and now() < i["expires"] == body.expires
                and body.action == i["causes"][0]["action"]
                and body.action in {r[2] for r in knowledge.rules}
            )
            if command == "reject":
                put("incident", dict(i, status="Rejected"))
            else:
                require(f["enabled"] and f["targets"][0] == i["service"])
                audit(role, "Approved · " + body.action, id)
                put("incident", dict(i, status="Verifying"))
                put("fault", dict(f, enabled=False))
                audit("Sandbox", "Executed · " + body.action, id)
                probes = []
                for _ in range(2):
                    batch = await lab.monitor()
                    probes.extend(x for x in batch if x["service"] in f["targets"])
                ok = len(probes) == 2 * len(f["targets"]) and all(
                    not x["bad"] for x in probes
                )
                if not ok:
                    put("fault", f)
                put(
                    "incident",
                    dict(
                        i,
                        status="Resolved" if ok else "Failed",
                        checks=probes,
                        end=now() if ok else None,
                    ),
                )
                audit(
                    "Monitor",
                    "Verification passed"
                    if ok
                    else "Verification failed · fault restored",
                    id,
                )
                return
        audit(role, command, id)


@api.get("/reports/{id}/{fmt}")
def download(id: str, fmt: Literal["md", "json", "pdf"], role=Depends(user)):
    from reportlab.pdfgen.canvas import Canvas

    r = get("report", id)
    require(r, 404)
    data = r["content"]
    i = data["incident"]
    title = f"Incident {id} / {i['service']} / {i['status']}"
    lines = [
        "# " + title,
        i["severity"]
        + " incident. "
        + str(len(i.get("checks", [])))
        + " verification samples.",
    ]
    for c in i.get("causes", []):
        lines.extend(
            [
                c["cause"] + " / " + c["trace"],
                "Proposed: " + c["action"],
                "Prevention: " + c["prevent"],
            ]
        )
    lines += ["## Timeline (UTC)"] + [
        datetime.datetime.fromtimestamp(a["ts"], datetime.UTC).isoformat()
        + " "
        + a["actor"]
        + " "
        + a["event"]
        for a in data["timeline"]
    ]
    content = "\n\n".join(lines)
    if fmt == "json":
        content = json.dumps(data, indent=2)
    if fmt == "pdf":
        buf = io.BytesIO()
        pdf = Canvas(buf)
        y = 790
        for line in lines:
            for part in textwrap.wrap(line, 75):
                pdf.drawString(40, y, part)
                y -= 19
                if y < 50:
                    pdf.showPage()
                    y = 790
        pdf.save()
        content = buf.getvalue()
    return Response(
        content,
        headers={"Content-Disposition": f'attachment; filename="sentinel-{id}.{fmt}"'},
        media_type={
            "pdf": "application/pdf",
            "json": "application/json",
            "md": "text/markdown",
        }[fmt],
    )


@api.get("/search")
def search(q: str, kind: str = "", role=Depends(user)):
    return knowledge.search(q[:300], kind, 20)


@api.post("/upload")
async def upload(file: UploadFile, role=Depends(admin)):
    data = await file.read(1000001)
    ext = file.filename.split(".")[-1].lower()
    require(ext in ["md", "txt", "pdf", "json"] and len(data) <= 1000000, 422)
    try:
        if ext == "pdf":
            from pypdf import PdfReader

            text = " ".join(
                p.extract_text() for p in PdfReader(io.BytesIO(data)).pages[:25]
            )
        else:
            text = data.decode()
            if ext == "json":
                json.loads(text)
    except Exception:
        raise HTTPException(422, "Invalid document")
    require(0 < len(text.strip()) <= 60000 and "\x00" not in text, 422)
    docs = rows("doc")
    require(not any(d["text"] == text for d in docs))
    knowledge.index(
        dict(
            title=file.filename[:120],
            kind="Upload",
            text=text,
            version=1
            + max([d["version"] for d in docs if d["title"] == file.filename] + [0]),
        )
    )
    audit(role, "Indexed document")


@api.post("/documents/{id}/{action}")
async def modify(id: str, action: Literal["delete", "index"], role=Depends(admin)):
    d = get("doc", id)
    require(d, 404)
    if action == "delete":
        knowledge.remove(id)
    else:
        knowledge.index(d)
    audit(role, action + " document " + id)


@api.post("/provider")
async def test_provider(role=Depends(admin)):
    return await provider.synthesize(rows("batch", 1)[0]["logs"][:1])


@api.post("/evaluate")
def evaluate(role=Depends(editor)):
    from .benchmark import evaluate

    result = put("run", evaluate())
    audit(role, "Offline evaluation")
    return result


@api.get("/operations/check")
async def check_live(request: Request, role=Depends(user)):
    started = time.monotonic()
    latest = rows("runtime", 1)
    require(latest and now() - latest[0]["ts"] < 45, 503)
    return dict(
        trace=request.state.trace,
        db_ms=round((time.monotonic() - started) * 1000, 2),
        ts=now(),
    )


@api.get("/operations")
async def live_state(role=Depends(user)):
    return operations.snapshot()


@api.post("/operations/{id}/investigate")
async def live_analysis(id: str, role=Depends(editor)):
    require(provider.name != "offline", 409)
    require(not operations.lock.locked(), 429)
    async with operations.lock:
        case = get("live_case", id)
        require(case, 404)
        if case.get("analysis", {}).get("summary"):
            return case["analysis"]
        require(now() - case.get("attempt", 0) >= 60, 429)
        put("live_case", dict(case, attempt=now()))
        result = await operations.investigate(case)
        put("live_case", dict(get("live_case", id), analysis=result))
        audit(role, "Live analysis " + result["provider"], id)
        return result


app.include_router(api)
app.mount("/", StaticFiles(directory="frontend/dist", html=True, check_dir=False))
