from fastapi import APIRouter, HTTPException, Request

from app.api.schemas import PredictionRequest, PredictionResponse

router = APIRouter()


@router.post("/predict", response_model=PredictionResponse)
@router.post("/api/v1/predict", response_model=PredictionResponse)
def predict(request: PredictionRequest, http_request: Request):
    service = getattr(http_request.app.state, "prediction_service", None)
    if service is None:
        raise HTTPException(status_code=503, detail="Сервис прогнозирования не инициализирован")
    return service.predict(request, trace_id=http_request.state.trace_id)
