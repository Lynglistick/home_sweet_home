"""Shared test setup for the protected prediction endpoint."""

import os

import pytest
from fastapi.testclient import TestClient


@pytest.fixture(autouse=True)
def configure_demo_api_auth(monkeypatch):
    """Configure test authentication without overriding Docker CI tokens."""

    # Container smoke tests must use the real CI token.
    if os.getenv("RUN_CONTAINER_TESTS") == "1":
        return

    monkeypatch.setenv("APP_DEMO_TOKEN", "local-test-only")
    monkeypatch.setenv("APP_DEMO_CAN_PREDICT", "true")

    original_post = TestClient.post

    def post_with_default_test_token(self, url, *args, **kwargs):
        if url in {"/api/v1/predict", "/predict"} and "headers" not in kwargs:
            kwargs["headers"] = {
                "Authorization": "Bearer local-test-only"
            }

        return original_post(self, url, *args, **kwargs)

    monkeypatch.setattr(
        TestClient,
        "post",
        post_with_default_test_token,
    )
