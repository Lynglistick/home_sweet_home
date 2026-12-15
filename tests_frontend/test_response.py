from pydantic import ValidationError
import pytest

from frontend.response_validation import PredictionData


BASE_BODY = {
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


def test_valid_model_response_is_accepted():
    result = PredictionData.model_validate(BASE_BODY)
    assert result.predicted_price == 8_500_000.0
    assert result.source == "model"


def test_explicit_fallback_response_is_accepted():
    body = {
        **BASE_BODY,
        "source": "fallback_rule",
        "manual_review_required": True,
    }
    result = PredictionData.model_validate(body)
    assert result.source == "fallback_rule"


@pytest.mark.parametrize(
    "changes",
    [
        {"predicted_price": 0},
        {"predicted_price": float("nan")},
        {"request_id": "other-id"},
        {"source": "fallback_rule", "manual_review_required": False},
        {"timestamp_utc": "2026-12-15T10:00:00"},
    ],
)
def test_inconsistent_or_invalid_response_is_rejected(changes):
    with pytest.raises(ValidationError):
        PredictionData.model_validate({**BASE_BODY, **changes})
