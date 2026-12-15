"""HTTP client isolated from Streamlit presentation code."""

from __future__ import annotations

import requests
from pydantic import ValidationError

from frontend.response_validation import PredictionData


class ApiClientError(Exception):
    """Safe user-facing error raised for API/configuration failures."""

    def __init__(self, code: str, message: str, retry_after: str | None = None):
        super().__init__(message)
        self.code = code
        self.message = message
        self.retry_after = retry_after


def request_prediction(
    api_url: str,
    token: str,
    payload: dict,
) -> PredictionData:
    """Call the protected prediction endpoint and validate its response."""

    if not token:
        raise ApiClientError("config", "Не настроен токен доступа к API")
    if not api_url:
        raise ApiClientError("config", "Не указан адрес API")

    try:
        response = requests.post(
            f"{api_url.rstrip('/')}/api/v1/predict",
            json=payload,
            headers={"Authorization": f"Bearer {token}"},
            timeout=(3, 10),
        )
    except requests.Timeout as exc:
        raise ApiClientError("timeout", "Сервер не ответил в установленное время") from exc
    except requests.ConnectionError as exc:
        raise ApiClientError("connection", "Сервис прогнозирования недоступен") from exc
    except requests.RequestException as exc:
        raise ApiClientError("network", "Не удалось выполнить сетевой запрос") from exc

    status_messages = {
        401: "Токен доступа не принят сервером",
        403: "У клиента нет разрешения на прогнозирование",
        422: "Характеристики квартиры не прошли серверную проверку",
        429: "Лимит запросов исчерпан",
        503: "Сервис пока не может обработать запрос",
    }
    if response.status_code != 200:
        retry_after = response.headers.get("Retry-After") if response.status_code == 429 else None
        message = status_messages.get(
            response.status_code,
            "Внутренняя ошибка сервера"
            if response.status_code >= 500
            else "Получен неожиданный HTTP-статус",
        )
        raise ApiClientError(str(response.status_code), message, retry_after=retry_after)

    try:
        body = response.json()
        result = PredictionData.model_validate(body)
    except (ValueError, TypeError, ValidationError) as exc:
        raise ApiClientError("contract", "Ответ сервера не соответствует контракту API") from exc

    return result
