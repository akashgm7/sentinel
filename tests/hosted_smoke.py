"""Run independently against a fresh, disposable hosted-mode process."""

import os
import secrets
import tempfile
from pathlib import Path

from fastapi.testclient import TestClient

host = "sentinel-test.onrender.com"
password = secrets.token_urlsafe(24)
with tempfile.TemporaryDirectory() as temp:
    os.environ.update(
        RENDER_EXTERNAL_HOSTNAME=host,
        ENGINEER_PASSWORD=password,
        DATABASE_URL="sqlite:///" + str(Path(temp) / "test.db"),
        PROVIDER="offline",
        DEMO_LOGIN="1",  # Even accidental demo opt-in must fail closed on Render.
    )
    from backend.main import app

    with TestClient(app, base_url="https://" + host, headers={"x-sentinel": "1"}) as c:
        assert c.get("/health").is_success
        assert c.get("/health", headers={"host": "foreign.example"}).status_code == 400
        assert c.get("/api/v1/state").json()["demo"] is False
        for role in ("Engineer", "Administrator", "Viewer"):
            assert c.post("/api/v1/login", json={"role": role}).status_code == 401
        login = c.post("/api/v1/login", json={"role": "Engineer", "password": password})
        assert login.is_success and "Secure" in login.headers["set-cookie"]
        assert c.get("/api/v1/state").json()["role"] == "Engineer"
        with c.websocket_connect(
            "wss://" + host + "/stream", headers={"origin": "https://" + host}
        ) as stream:
            first = stream.receive_json()["revision"]
            assert stream.receive_json()["revision"] != first
        print("Hosted login and live WebSocket revisions passed")
