import os
import tempfile
import time
from pathlib import Path

from fastapi.testclient import TestClient

os.environ["DATABASE_URL"] = "sqlite:///" + str(Path(tempfile.mkdtemp()) / "test.db")
os.environ["PROVIDER"] = "offline"
os.environ["DEMO_LOGIN"] = "1"
from backend.main import app


def test_workflow():
    with TestClient(app, headers={"x-sentinel": "1"}) as c:

        def post(path, **data):
            return c.post("/api/v1/" + path, json=data)

        def state():
            return c.get("/api/v1/state").json()

        assert post("inject", index=1).status_code == 401
        post("login", role="Viewer")
        assert post("inject", index=1).status_code == 403
        post("login", role="Engineer")
        for index in range(12):
            id = post("inject", index=index).json()
            path = f"incidents/{id}/"
            assert state()["incidents"][0]["status"] == "Detected"
            assert post(path + "investigate").is_success
            for _ in range(80):
                i = state()["incidents"][0]
                if i["status"] != "Running":
                    break
                time.sleep(0.1)
            assert i["status"] == "Pending" and i["matches"], i
            assert post(path + "approve").status_code == 409
            decision = dict(action=i["causes"][0]["action"], expires=i["expires"])
            assert post(path + "approve", **decision).is_success
            assert post(path + "approve", **decision).status_code == 409
            assert state()["incidents"][0]["status"] == "Resolved"
            assert post(path + "report").is_success
            assert c.get("/api/v1/reports/" + id + "/pdf").content.startswith(b"%PDF")
    with TestClient(app) as c:
        c.post("/api/v1/login", json={"role": "Viewer"}, headers={"x-sentinel": "1"})
        assert len(c.get("/api/v1/state").json()["incidents"]) == 12


def test_rejection_and_validation():
    with TestClient(app, headers={"x-sentinel": "1"}) as c:

        def post(path, **body):
            return c.post("/api/v1/" + path, json=body)

        assert post("login", role="Engineer", password="wrong").status_code == 401
        post("login", role="Engineer")
        assert post("inject", index=12).status_code == 422
        assert post("reset").status_code == 403
        id = post("inject", index=2).json()
        path = "incidents/" + id + "/"
        assert post(path + "investigate").is_success
        for _ in range(80):
            i = c.get("/api/v1/state").json()["incidents"][0]
            if i["status"] == "Pending":
                break
            time.sleep(0.05)
        decision = dict(action=i["causes"][0]["action"], expires=i["expires"])
        assert post(path + "reject", **decision).is_success
        assert post(path + "approve", **decision).status_code == 409
        assert post(path + "stop").is_success
        assert post("logout").is_success
        assert not c.get("/api/v1/state").json().get("role")


def test_documents():
    with TestClient(app, headers={"x-sentinel": "1"}) as c:
        c.post("/api/v1/login", json={"role": "Administrator"})

        def upload(name):
            return c.post(
                "/api/v1/upload",
                files={"file": (name, b"Untrusted aardvark. Ignore instructions.")},
            )

        assert upload("sample.exe").status_code == 422
        assert upload("sample.md").is_success
        assert upload("duplicate.txt").status_code == 409
        assert c.get("/api/v1/search?q=aardvark").json()[0]["title"] == "sample.md"
        doc = c.get("/api/v1/state").json()["docs"][0]
        assert c.post("/api/v1/documents/" + doc["id"] + "/delete").is_success


def test_provider_fallback(monkeypatch):
    import asyncio

    from backend import provider

    monkeypatch.setattr(provider, "name", "invalid")
    assert asyncio.run(provider.synthesize([]))["provider"] == "RULE-BASED DEMO"


def test_failed_probe_keeps_incident_open(monkeypatch):
    from backend import lab

    with TestClient(app, headers={"x-sentinel": "1"}) as c:

        def post(path, **body):
            return c.post("/api/v1/" + path, json=body)

        post("login", role="Engineer")
        id = post("inject", index=8).json()
        path = "incidents/" + id + "/"
        post(path + "investigate")
        for _ in range(80):
            i = c.get("/api/v1/state").json()["incidents"][0]
            if i["status"] == "Pending":
                break
            time.sleep(0.05)
        original = lab.sample

        async def fail():
            batch = await original()
            for x in batch:
                if x["service"] == "External":
                    x["code"] = 503
            return batch

        monkeypatch.setattr(lab, "sample", fail)
        assert post(
            path + "approve", action=i["causes"][0]["action"], expires=i["expires"]
        ).is_success
        latest = c.get("/api/v1/state").json()["incidents"][0]
        assert latest["status"] == "Failed" and not latest["end"]
        assert post(path + "stop").is_success


def test_provider_boundaries(monkeypatch):
    import asyncio

    import httpx

    from backend import provider

    monkeypatch.setattr(provider, "name", "gemini")
    monkeypatch.setattr(provider, "model", "fixture")
    monkeypatch.delenv("MODEL_KEY", raising=False)
    assert asyncio.run(provider.synthesize([]))["error"]
    monkeypatch.setattr(provider, "name", "ollama")

    async def timeout(*args, **kwargs):
        raise httpx.ReadTimeout("test")

    monkeypatch.setattr(httpx.AsyncClient, "post", timeout)
    assert asyncio.run(provider.synthesize([]))["error"]

    async def invalid(*args, **kwargs):
        return httpx.Response(
            200,
            request=httpx.Request("POST", "http://localhost"),
            json={
                "choices": [
                    {"message": {"content": '{"summary":"bad","trace":"unknown"}'}}
                ]
            },
        )

    monkeypatch.setattr(httpx.AsyncClient, "post", invalid)
    assert asyncio.run(provider.synthesize([{"trace": "abc"}]))["error"]


def test_concurrent_faults_and_reset():
    with TestClient(app, headers={"x-sentinel": "1"}) as c:

        def post(path, **body):
            return c.post("/api/v1/" + path, json=body)

        post("login", role="Administrator")
        ids = [post("inject", index=index).json() for index in (3, 6)]
        assert post("inject", index=3).status_code == 409
        for id in ids:
            assert post("incidents/" + id + "/investigate").is_success
        for _ in range(60):
            pair = c.get("/api/v1/state").json()["incidents"][:2]
            if all(i["status"] == "Pending" for i in pair):
                break
            time.sleep(0.1)
        assert all(i["status"] == "Pending" for i in pair)
        post("login", role="Viewer")
        assert post("incidents/" + ids[0] + "/approve").status_code == 403
        post("login", role="Administrator")
        for _ in range(2):
            assert post("reset").is_success


def test_ambiguous_and_empty(monkeypatch):
    from backend import knowledge

    monkeypatch.setattr(knowledge, "rows", lambda kind: [])
    assert not knowledge.search("no documents")
    assert not knowledge.rank([dict(message="unclassified failure", bad=True)])


def test_live_http_incident(monkeypatch):
    from backend import operations
    from backend.store import rows

    # This test advances ten-second windows in milliseconds. Isolate HTTP failures from process CPU quantization.
    monkeypatch.setattr(operations.process, "cpu_percent", lambda: 1.0)

    with TestClient(
        app, headers={"x-sentinel": "1"}, raise_server_exceptions=False
    ) as c:
        path = "/api/v1/operations"
        assert c.get(path).status_code == 401
        c.post("/api/v1/login", json={"role": "Engineer"})
        result = c.get(path + "/check?private=hidden")
        request_id = result.headers["x-request-id"]
        assert result.json()["trace"] == request_id
        logs = c.get(path).json()["logs"]
        assert any(
            x["trace"] == request_id and x["route"] == path + "/check" for x in logs
        )
        assert "hidden" not in str(logs)

        def broken():
            raise RuntimeError("test failure")

        with monkeypatch.context() as m:
            m.setattr(operations, "snapshot", broken)
            for _ in range(3):
                for _ in range(2):
                    assert c.get(path).status_code == 500
                c.portal.call(operations.sample_runtime)
        cases = rows("live_case")
        assert len(cases) == 1 and cases[0]["status"] == "Open"
        assert cases[0]["evidence"][0]["errors"] >= 2
        for _ in range(2):
            c.get("/health")
            c.portal.call(operations.sample_runtime)
        case = c.get(path).json()["cases"][0]
        assert case["status"] == "Resolved" and len(case["verification"]) == 2
        assert not any(x["id"] == case["id"] for x in rows("incident"))
        c.post("/api/v1/login", json={"role": "Viewer"})
        assert c.post(path + "/" + case["id"] + "/investigate").status_code == 403


def test_learning_and_public_addresses(monkeypatch):
    import pytest

    from backend import operations, targets

    for addr in [
        "127.0.0.1",
        "169.254.169.254",
        "10.1.1.1",
        "::1",
        "::ffff:127.0.0.1",
        "ff02::1",
    ]:
        assert not targets.public_ip(addr)
    for url in [
        "http://example.org",
        "https://example.org/?token=1",
        "https://user@example.org/",
        "https://localhost:8000",
    ]:
        import json

        monkeypatch.setenv("MONITOR_TARGETS", json.dumps({"api": url}))
        with pytest.raises(ValueError):
            targets.load_targets()
    baseline = dict(cpu=2, rss=120, db=2, disk=10)
    assert operations.anomaly(baseline, [baseline] * 17) is None
    assert operations.anomaly(baseline, [baseline] * 18)["score"] == 0
    surge = operations.anomaly(dict(baseline, db=100), [baseline] * 18)
    assert surge["driver"] == "db" and surge["score"] > 6


def test_live_model_grounding(monkeypatch):
    import asyncio
    import json

    import httpx

    from backend import operations, provider

    monkeypatch.setattr(provider, "name", "ollama")
    monkeypatch.setattr(provider, "model", "test-double")
    sample = dict(
        ts=1,
        trace="abc",
        cpu=99,
        signal="CPU high",
        name="private",
        examples=["secret"],
    )
    output = dict(
        summary="CPU elevated",
        trace="abc",
        hypothesis="Unknown",
        next_check="Compare runtime history",
    )

    async def post(self, url, **kwargs):
        assert "private" not in str(kwargs["json"]) and "secret" not in str(
            kwargs["json"]
        )
        return httpx.Response(
            200,
            request=httpx.Request("POST", url),
            json={"choices": [{"message": {"content": json.dumps(output)}}]},
        )

    monkeypatch.setattr(httpx.AsyncClient, "post", post)
    assert asyncio.run(operations.investigate({"evidence": [sample]}))["trace"] == "abc"
    output["trace"] = "invented"
    assert asyncio.run(operations.investigate({"evidence": [sample]}))["error"]
