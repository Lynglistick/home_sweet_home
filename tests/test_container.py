"""Smoke tests for an already running Docker container.

Run after `docker run`: RUN_CONTAINER_TESTS=1 python -m pytest tests/test_container.py -v
"""

import os

import pytest
import requests

BASE_URL = os.getenv("APARTMENT_API_URL", "http://localhost:8000")
pytestmark = pytest.mark.skipif(
    os.getenv("RUN_CONTAINER_TESTS") != "1",
    reason="Smoke tests run only when RUN_CONTAINER_TESTS=1 is set",
)


def test_container_health():
    response = requests.get(f"{BASE_URL}/health", timeout=5)
    assert response.status_code == 200
    assert response.json()["fallback_enabled"] is True


def test_container_predict():
    token = os.getenv("APP_DEMO_TOKEN", "").strip()
    assert token, "APP_DEMO_TOKEN must be set for container smoke tests"

    payload = {
        "area_total": 56.5,
        "rooms": 2,
        "floor": 5,
        "floors_total": 12,
        "kitchen_area": 9.2,
        "metro_minutes": 8,
        "building_year": 2008,
        "district": "central",
    }

    headers = {
        "Authorization": f"Bearer {token}"
    }

    response = requests.post(
        f"{BASE_URL}/predict",
        json=payload,
        headers=headers,
        timeout=10,
    )

    assert response.status_code == 200

    body = response.json()
    assert body["predicted_price"] > 0
    assert body["source"] in {"model", "fallback_rule"}
    assert body["model_version"]
    assert body["trace_id"]
