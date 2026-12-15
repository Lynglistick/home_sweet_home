"""Educational Bearer authentication for the prediction API.

This single-token implementation is intended for coursework, not as a full
identity provider. Secrets are read from environment variables only.
"""

from __future__ import annotations

import os
import secrets
from dataclasses import dataclass

from fastapi import HTTPException, Security
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

bearer_scheme = HTTPBearer(auto_error=False)


@dataclass(frozen=True)
class ApiClient:
    """Identity and permission assigned to the authenticated demo client."""

    client_id: str
    can_predict: bool = True


def authenticate_client(
    credentials: HTTPAuthorizationCredentials | None = Security(bearer_scheme),
) -> ApiClient:
    """Validate the Bearer token and resolve the demo client's permissions."""

    expected_token = os.getenv("APP_DEMO_TOKEN", "").strip()
    if not expected_token:
        raise HTTPException(
            status_code=503,
            detail="Учетные данные API не настроены на сервере",
        )

    supplied_token = credentials.credentials if credentials else ""
    if not supplied_token or not secrets.compare_digest(supplied_token, expected_token):
        raise HTTPException(
            status_code=401,
            detail="Недействительные учетные данные",
            headers={"WWW-Authenticate": "Bearer"},
        )

    can_predict = os.getenv("APP_DEMO_CAN_PREDICT", "true").strip().lower() in {
        "1",
        "true",
        "yes",
        "on",
    }
    return ApiClient(
        client_id=os.getenv("APP_DEMO_CLIENT_ID", "local-demo-client"),
        can_predict=can_predict,
    )


def require_predict_permission(
    client: ApiClient = Security(authenticate_client),
) -> ApiClient:
    """Reject authenticated clients that do not have prediction permission."""

    if not client.can_predict:
        raise HTTPException(status_code=403, detail="Клиенту запрещено получать прогнозы")
    return client
