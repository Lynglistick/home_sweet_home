import numpy as np
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.repositories.model_repository import ModelRepository


class FakePreprocessor:
    def transform(self, frame):
        return frame[["area_total"]].to_numpy()

    def get_feature_names_out(self):
        return np.array(["area_total"])


class FakeModel:
    def predict(self, values):
        return np.full(shape=(len(values),), fill_value=8_500_000.0)


def valid_payload():
    return {
        "area_total": 56.5,
        "rooms": 2,
        "floor": 5,
        "floors_total": 12,
        "kitchen_area": 9.2,
        "metro_minutes": 8,
        "building_year": 2008,
        "district": "central",
    }


@pytest.fixture

def client(monkeypatch):
    monkeypatch.setattr(
        ModelRepository,
        "load",
        lambda self: (FakeModel(), FakePreprocessor(), "test-1.0"),
    )
    with TestClient(app) as test_client:
        yield test_client


def test_predict_success_returns_trace_and_model_metadata(client):
    response = client.post("/api/v1/predict", json=valid_payload())
    assert response.status_code == 200
    body = response.json()
    assert body["predicted_price"] == 8_500_000
    assert body["model_version"] == "test-1.0"
    assert body["source"] == "model"
    assert body["trace_id"] == response.headers["X-Trace-ID"]
    assert body["request_id"] == body["trace_id"]
    assert body["latency_ms"] >= 0


def test_invalid_floor_returns_422(client):
    payload = valid_payload()
    payload["floor"] = 15
    response = client.post("/api/v1/predict", json=payload)
    assert response.status_code == 422


def test_invalid_kitchen_area_returns_422(client):
    payload = valid_payload()
    payload["kitchen_area"] = 60
    response = client.post("/api/v1/predict", json=payload)
    assert response.status_code == 422


def test_health_reports_loaded_model(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["model_loaded"] is True
    assert response.json()["status"] == "ok"
    assert response.json()["model_status"] == "healthy"


def test_lab_endpoint_alias_predict(client):
    response = client.post("/predict", json=valid_payload())
    assert response.status_code == 200
    assert response.json()["source"] == "model"
