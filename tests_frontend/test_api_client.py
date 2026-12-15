import requests
import pytest

from frontend.api_client import ApiClientError, request_prediction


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
BODY = {
    "request_id": "request-123",
    "trace_id": "request-123",
    "predicted_price": 8_500_000.0,
    "currency": "RUB",
    "model_version": "1.4.0",
    "source": "model",
    "latency_ms": 12.5,
    "manual_review_required": False,
    "timestamp_utc": "2026-12-15T10:00:00Z",
}


class FakeResponse:
    def __init__(self, status_code=200, body=None, headers=None):
        self.status_code = status_code
        self._body = BODY if body is None else body
        self.headers = headers or {}

    def json(self):
        if isinstance(self._body, Exception):
            raise self._body
        return self._body


def test_success_sends_bearer_and_timeout(monkeypatch):
    captured = {}

    def fake_post(url, **kwargs):
        captured["url"] = url
        captured.update(kwargs)
        return FakeResponse()

    monkeypatch.setattr(requests, "post", fake_post)
    result = request_prediction("http://api.test/", "local-token", PAYLOAD)
    assert result.predicted_price == BODY["predicted_price"]
    assert captured["url"] == "http://api.test/api/v1/predict"
    assert captured["headers"] == {"Authorization": "Bearer local-token"}
    assert captured["timeout"] == (3, 10)


@pytest.mark.parametrize("status", [401, 403, 422, 429, 503])
def test_http_errors_are_converted_to_safe_messages(monkeypatch, status):
    monkeypatch.setattr(
        requests,
        "post",
        lambda *args, **kwargs: FakeResponse(status, headers={"Retry-After": "9"}),
    )
    with pytest.raises(ApiClientError) as exc_info:
        request_prediction("http://api.test", "local-token", PAYLOAD)
    assert exc_info.value.code == str(status)
    if status == 429:
        assert exc_info.value.retry_after == "9"


def test_empty_token_is_rejected_without_network_call(monkeypatch):
    def unexpected_call(*args, **kwargs):
        raise AssertionError("Network must not be called without a token")

    monkeypatch.setattr(requests, "post", unexpected_call)
    with pytest.raises(ApiClientError) as exc_info:
        request_prediction("http://api.test", "", PAYLOAD)
    assert exc_info.value.code == "config"


def test_timeout_is_reported(monkeypatch):
    def timeout(*args, **kwargs):
        raise requests.Timeout()

    monkeypatch.setattr(requests, "post", timeout)
    with pytest.raises(ApiClientError) as exc_info:
        request_prediction("http://api.test", "local-token", PAYLOAD)
    assert exc_info.value.code == "timeout"


def test_connection_error_is_reported(monkeypatch):
    def connection_error(*args, **kwargs):
        raise requests.ConnectionError()

    monkeypatch.setattr(requests, "post", connection_error)
    with pytest.raises(ApiClientError) as exc_info:
        request_prediction("http://api.test", "local-token", PAYLOAD)
    assert exc_info.value.code == "connection"


def test_invalid_json_is_reported_as_contract_error(monkeypatch):
    monkeypatch.setattr(
        requests,
        "post",
        lambda *args, **kwargs: FakeResponse(body=ValueError("invalid json")),
    )
    with pytest.raises(ApiClientError) as exc_info:
        request_prediction("http://api.test", "local-token", PAYLOAD)
    assert exc_info.value.code == "contract"


def test_malformed_contract_is_not_returned_as_prediction(monkeypatch):
    monkeypatch.setattr(
        requests,
        "post",
        lambda *args, **kwargs: FakeResponse(body={"unexpected": True}),
    )
    with pytest.raises(ApiClientError) as exc_info:
        request_prediction("http://api.test", "local-token", PAYLOAD)
    assert exc_info.value.code == "contract"


def test_fallback_response_is_accepted_but_explicit(monkeypatch):
    fallback_body = {
        **BODY,
        "source": "fallback_rule",
        "manual_review_required": True,
    }
    monkeypatch.setattr(
        requests,
        "post",
        lambda *args, **kwargs: FakeResponse(body=fallback_body),
    )
    result = request_prediction("http://api.test", "local-token", PAYLOAD)
    assert result.source == "fallback_rule"
    assert result.manual_review_required is True
