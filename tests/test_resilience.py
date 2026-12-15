import numpy as np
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
        raise RuntimeError("simulated model failure")


def payload():
    return {
        "area_total": 60.0,
        "rooms": 2,
        "floor": 4,
        "floors_total": 10,
        "kitchen_area": 10.0,
        "metro_minutes": 12,
        "building_year": 2010,
        "district": "north",
    }


def test_missing_model_uses_explicit_fallback(monkeypatch):
    monkeypatch.setattr(ModelRepository, "load", lambda self: (None, None, "test-1.0"))
    with TestClient(app) as client:
        response = client.post("/api/v1/predict", json=payload())
        assert response.status_code == 200
        body = response.json()
        assert body["source"] == "fallback_rule"
        assert body["predicted_price"] == 60.0 * 180_000.0
        assert body["manual_review_required"] is True


def test_runtime_model_failure_activates_fallback(monkeypatch):
    monkeypatch.setattr(
        ModelRepository,
        "load",
        lambda self: (FakeModel(), FakePreprocessor(), "test-1.0"),
    )
    with TestClient(app) as client:
        response = client.post("/api/v1/predict", json=payload())
        assert response.status_code == 200
        assert response.json()["source"] == "fallback_rule"
        assert response.json()["manual_review_required"] is True
