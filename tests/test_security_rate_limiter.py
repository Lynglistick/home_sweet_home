"""API access-control, readiness and sliding-window tests for Lab 7."""

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from app.core.rate_limiter import MemoryRateLimiter
from app.main import app
from app.repositories.model_repository import ModelRepository


PAYLOAD = {
    "area_total": 56.5,
    "rooms": 2,
    "floor": 5,
    "floors_total": 12,
    "kitchen_area": 9.2,
    "metro_minutes": 8,
    "building_year": 2008,
    "district": "central",
}


def test_missing_bearer_token_returns_401(monkeypatch):
    monkeypatch.setenv("APP_DEMO_TOKEN", "correct-test-token")
    with TestClient(app) as client:
        response = client.post("/api/v1/predict", json=PAYLOAD, headers={})
    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"


def test_invalid_bearer_token_returns_401(monkeypatch):
    monkeypatch.setenv("APP_DEMO_TOKEN", "correct-test-token")
    with TestClient(app) as client:
        response = client.post(
            "/api/v1/predict",
            json=PAYLOAD,
            headers={"Authorization": "Bearer wrong-token"},
        )
    assert response.status_code == 401


def test_unconfigured_server_token_returns_503(monkeypatch):
    monkeypatch.delenv("APP_DEMO_TOKEN", raising=False)
    with TestClient(app) as client:
        response = client.post("/api/v1/predict", json=PAYLOAD, headers={})
    assert response.status_code == 503


def test_authenticated_client_without_permission_returns_403(monkeypatch):
    monkeypatch.setenv("APP_DEMO_TOKEN", "correct-test-token")
    monkeypatch.setenv("APP_DEMO_CAN_PREDICT", "false")
    with TestClient(app) as client:
        response = client.post(
            "/api/v1/predict",
            json=PAYLOAD,
            headers={"Authorization": "Bearer correct-test-token"},
        )
    assert response.status_code == 403


def test_rate_limit_returns_429_and_retry_after(monkeypatch):
    monkeypatch.setenv("APP_DEMO_TOKEN", "local-test-only")
    monkeypatch.setenv("APP_DEMO_CAN_PREDICT", "true")
    monkeypatch.setenv("RATE_LIMIT_REQUESTS", "1")
    monkeypatch.setenv("RATE_LIMIT_WINDOW_SECONDS", "60")
    headers = {"Authorization": "Bearer local-test-only"}
    with TestClient(app) as client:
        first = client.post("/api/v1/predict", json=PAYLOAD, headers=headers)
        second = client.post("/api/v1/predict", json=PAYLOAD, headers=headers)
    assert first.status_code == 200
    first_body = first.json()
    assert first_body["request_id"] == first_body["trace_id"]
    assert first_body["source"] in {"model", "fallback_rule"}
    assert second.status_code == 429
    assert int(second.headers["retry-after"]) >= 1


def test_ready_returns_503_when_model_cannot_be_loaded(monkeypatch):
    def fail_load(self):
        raise RuntimeError("test-only missing model")

    monkeypatch.setattr(ModelRepository, "load", fail_load)
    with TestClient(app) as client:
        health = client.get("/health")
        ready = client.get("/ready")
    assert health.status_code == 200
    assert ready.status_code == 503


def test_sliding_window_expires_and_isolates_clients():
    now = [0.0]
    limiter = MemoryRateLimiter(limit=1, window_seconds=10, clock=lambda: now[0])
    limiter.check("client-a")
    limiter.check("client-b")
    with pytest.raises(HTTPException) as exc_info:
        limiter.check("client-a")
    assert exc_info.value.status_code == 429
    assert int(exc_info.value.headers["Retry-After"]) == 10

    now[0] = 10.0
    limiter.check("client-a")


def test_openapi_exposes_bearer_security_scheme():
    with TestClient(app) as client:
        openapi = client.get("/openapi.json").json()
    schemes = openapi.get("components", {}).get("securitySchemes", {})
    assert any(value.get("scheme") == "bearer" for value in schemes.values())


def test_invalid_apartment_features_return_422(monkeypatch):
    monkeypatch.setenv("APP_DEMO_TOKEN", "local-test-only")
    invalid_payload = {**PAYLOAD, "floor": 13}
    with TestClient(app) as client:
        response = client.post(
            "/api/v1/predict",
            json=invalid_payload,
            headers={"Authorization": "Bearer local-test-only"},
        )
    assert response.status_code == 422
