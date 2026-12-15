"""FastAPI dependencies for authenticated and rate-limited predictions."""

from __future__ import annotations

from fastapi import Depends, Request

from app.core.rate_limiter import MemoryRateLimiter
from app.core.security import ApiClient, require_predict_permission


def get_rate_limiter(request: Request) -> MemoryRateLimiter:
    """Return the app-scoped limiter; lazily initialize it for isolated tests."""

    limiter = getattr(request.app.state, "rate_limiter", None)
    if limiter is None:
        limiter = MemoryRateLimiter.from_environment()
        request.app.state.rate_limiter = limiter
    return limiter


def admit_prediction(
    client: ApiClient = Depends(require_predict_permission),
    limiter: MemoryRateLimiter = Depends(get_rate_limiter),
) -> ApiClient:
    """Authenticate, authorize and count the request before inference."""

    limiter.check(client.client_id)
    return client
