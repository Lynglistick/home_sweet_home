import pytest
from fastapi.testclient import TestClient

import numpy as np

from app.api.schemas import PredictionRequest
from app.services.prediction_service import PredictionService

from app.main import app


@pytest.fixture
def service():
    # Тестовая модель, возвращающая фиксированную цену.
    class CompatibleModel:
        def predict(self, frame):
            return np.array([8_500_000.0] * len(frame))

    # Тестовый препроцессор.
    class CompatiblePreprocessor:
        def transform(self, frame):
            return np.zeros((len(frame), 1))

        def get_feature_names_out(self):
            return np.array(["dummy_feature"])

    return PredictionService(
        CompatibleModel(),
        CompatiblePreprocessor(),
        "test-1.0",
    )


@pytest.fixture
def client(service):
    app.state.prediction_service = service
    return TestClient(app)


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


def test_valid_request_returns_typed_prediction(client):
    response = client.post("/api/v1/predict", json=valid_payload())
    assert response.status_code == 200
    body = response.json()
    assert body["predicted_price"] == 8_500_000
    assert body["model_version"] == "test-1.0"
    assert body["request_id"]


def test_different_input_is_processed(client):
    payload = valid_payload()
    payload["area_total"] = 190
    response = client.post("/api/v1/predict", json=payload)
    assert response.status_code == 200
    assert response.json()["manual_review_required"] is True


def test_invalid_floor_is_rejected(client):
    payload = valid_payload()
    payload["floor"] = 15
    response = client.post("/api/v1/predict", json=payload)
    assert response.status_code == 422


def test_kitchen_cannot_exceed_total_area():
    payload = valid_payload()
    payload["kitchen_area"] = 60
    with pytest.raises(ValueError):
        PredictionRequest(**payload)


def test_missing_model_returns_controlled_error():
    app.state.prediction_service = None
    client = TestClient(app)
    response = client.post("/api/v1/predict", json=valid_payload())
    assert response.status_code == 503
