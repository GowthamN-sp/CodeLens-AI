from collections import OrderedDict
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

import backend.main as main
from backend.config import get_cors_origins


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(main, "_request_windows", OrderedDict())
    monkeypatch.setattr("backend.api.health.get_collection", lambda: SimpleNamespace(count=lambda: 13))
    return TestClient(main.app)


@pytest.mark.parametrize("origin", [
    "http://localhost:5173", "http://127.0.0.1:5173",
    "http://localhost:5174", "http://127.0.0.1:5174",
])
def test_development_health_and_chat_preflight_allow_vite_ports(client, origin):
    response = client.get("/api/health", headers={"Origin": origin})
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == origin
    response = client.options("/api/chat/stream", headers={
        "Origin": origin,
        "Access-Control-Request-Method": "POST",
        "Access-Control-Request-Headers": "content-type",
    })
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == origin
    assert not main._request_windows


@pytest.mark.parametrize("origin", ["https://untrusted.example", "http://localhost.evil.example:5174", "http://localhost:9999"])
def test_unknown_origins_are_not_allowed(client, origin):
    response = client.options("/api/chat/stream", headers={
        "Origin": origin, "Access-Control-Request-Method": "POST",
    })
    assert response.status_code == 400
    assert "access-control-allow-origin" not in response.headers


def test_guard_errors_keep_cors_headers(client, monkeypatch):
    origin = "http://localhost:5174"
    response = client.post("/api/chat/stream", content=b"x" * 17000, headers={"Origin": origin})
    assert response.status_code == 413
    assert response.headers["access-control-allow-origin"] == origin
    monkeypatch.setattr(main, "MAX_REQUESTS_PER_MINUTE", 0)
    response = client.post("/api/chat/stream", json={"question": "query"}, headers={"Origin": origin})
    assert response.status_code == 429
    assert response.headers["access-control-allow-origin"] == origin


def test_configuration_keeps_production_origins_explicit(monkeypatch):
    monkeypatch.delenv("CORS_ORIGINS", raising=False)
    assert "http://localhost:5174" in get_cors_origins("development")
    assert get_cors_origins("production") == []
    monkeypatch.setenv("CORS_ORIGINS", " https://demo.example, https://preview.example ")
    expected = ["https://demo.example", "https://preview.example"]
    assert get_cors_origins("production") == expected
    assert get_cors_origins("development") == expected
