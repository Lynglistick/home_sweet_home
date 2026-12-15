"""Versioned prediction endpoints."""

from fastapi import APIRouter, Depends, HTTPException, Request

from app.api.dependencies import admit_prediction
from app.api.schemas import PredictionRequest, PredictionResponse
from app.core.security import ApiClient

router = APIRouter()

_ERROR_RESPONSES = {
    401: {"description": "Отсутствующий или недействительный Bearer-токен"},
    403: {"description": "Клиент аутентифицирован, но не имеет права прогнозирования"},
    422: {"description": "Входные характеристики квартиры не прошли валидацию"},
    429: {"description": "Квота запросов исчерпана; см. заголовок Retry-After"},
    503: {"description": "Сервис или конфигурация доступа недоступны"},
}


@router.post("/predict", response_model=PredictionResponse, include_in_schema=False)
@router.post(
    "/api/v1/predict",
    response_model=PredictionResponse,
    responses=_ERROR_RESPONSES,
    tags=["Prediction"],
    summary="Предсказать стоимость квартиры",
)
def predict(
    prediction_request: PredictionRequest,
    http_request: Request,
    _client: ApiClient = Depends(admit_prediction),
) -> PredictionResponse:
    service = getattr(http_request.app.state, "prediction_service", None)
    if service is None:
        raise HTTPException(status_code=503, detail="Сервис прогнозирования не инициализирован")
    return service.predict(prediction_request, trace_id=http_request.state.trace_id)
