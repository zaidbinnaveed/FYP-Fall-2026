"""Demo profile wiring: tables created at startup on SQLite, readiness without storage, CORS."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.main import create_app


@pytest.fixture
def demo_client(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> TestClient:
    monkeypatch.setenv("APP_PROFILE", "demo")
    monkeypatch.setenv("DATABASE_URL", f"sqlite+aiosqlite:///{(tmp_path / 'demo.db').as_posix()}")
    get_settings.cache_clear()
    return TestClient(create_app(get_settings()))


def test_demo_startup_creates_tables_and_is_ready(demo_client: TestClient) -> None:
    with demo_client as client:
        ready = client.get("/readyz")
        assert ready.status_code == 200
        assert ready.json()["checks"] == {"db": "ok"}
        assert client.get("/api/v1/auth/config").json()["demo_mode"] is True
        response = client.post("/api/v1/auth/login", json={"email": "x@y.zz", "password": "p"})
        assert response.status_code == 401  # the tables exist; the account does not


def test_cors_allows_the_vite_origin_with_credentials(demo_client: TestClient) -> None:
    with demo_client as client:
        response = client.options(
            "/api/v1/auth/login",
            headers={
                "Origin": "http://localhost:5173",
                "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers": "content-type",
            },
        )
        assert response.status_code == 200
        assert response.headers["access-control-allow-origin"] == "http://localhost:5173"
        assert response.headers["access-control-allow-credentials"] == "true"


def test_cors_refuses_other_origins(demo_client: TestClient) -> None:
    with demo_client as client:
        response = client.get("/healthz", headers={"Origin": "http://evil.example"})
        assert "access-control-allow-origin" not in response.headers
