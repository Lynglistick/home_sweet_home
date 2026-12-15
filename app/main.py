"""FastAPI application entry point."""

from __future__ import annotations

import os
from contextlib import asynccontextmanager
from uuid import uuid4

from fastapi import FastAPI, HTTPException, Request

from app.api.routes import router
from app.core.config import MODEL_VERSION
from app.core.logger import get_json_logger
from app.core.rate_limiter import MemoryRateLimiter
from app.repositories.model_repository import ModelRepository
from app.services.prediction_service import PredictionService

logger = get_json_logger()


@asynccontextmanager
async def lifespan(application: FastAPI):
    """Load model/preprocessor once and initialize process-local request quota."""

    application.state.rate_limiter = MemoryRateLimiter.from_environment()
    try:
        model, preprocessor, version = ModelRepository().load()
        application.state.prediction_service = PredictionService(model, preprocessor, version)
        logger.info("model_loaded", extra={"extra_data": {"model_version": version}})
    except Exception as exc:  # Keep liveness available; fallback is explicit in the response.
        application.state.prediction_service = PredictionService(None, None, MODEL_VERSION)
        logger.warning(
            "model_unavailable_fallback_enabled",
            extra={"extra_data": {"reason": type(exc).__name__, "model_version": MODEL_VERSION}},
        )
    yield


app = FastAPI(
    title="Apartment Price Prediction AI",
    description=(
        "Учебный API оценки стоимости квартиры. Доступ защищен Bearer-токеном; "
        "резервная эвристика явно помечается и требует ручной проверки."
    ),
    version=MODEL_VERSION,
    lifespan=lifespan,
)
app.include_router(router)


@app.middleware("http")
async def add_trace_id(request: Request, call_next):
    trace_id = str(uuid4())
    request.state.trace_id = trace_id
    response = await call_next(request)
    response.headers["X-Trace-ID"] = trace_id
    return response


@app.get("/health", tags=["Monitoring"], summary="Проверка работоспособности процесса")
def health(request: Request):
    service = getattr(request.app.state, "prediction_service", None)
    model_loaded = bool(service and service.model_available)
    return {
        "status": "ok",
        "model_status": "healthy" if model_loaded else "degraded",
        "model_loaded": model_loaded,
        "fallback_enabled": service is not None,
        "model_version": service.model_version if service else MODEL_VERSION,
    }


@app.get("/ready", tags=["Monitoring"], summary="Проверка готовности модели")
def ready(request: Request):
    service = getattr(request.app.state, "prediction_service", None)
    if service is None or not service.model_available:
        raise HTTPException(
            status_code=503,
            detail={
                "status": "not_ready",
                "model_loaded": False,
                "fallback_enabled": service is not None,
            },
        )
    return {
        "status": "ready",
        "model_loaded": True,
        "model_version": service.model_version,
    }


@app.get("/metrics", tags=["Monitoring"], summary="Минимальная информация о модели")
def metrics(request: Request):
    service = getattr(request.app.state, "prediction_service", None)
    return {
        "service": "apartment-price-prediction",
        "model_version": service.model_version if service else MODEL_VERSION,
        "model_loaded": bool(service and service.model_available),
        "rate_limit_requests": int(os.getenv("RATE_LIMIT_REQUESTS", "60")),
        "rate_limit_window_seconds": float(os.getenv("RATE_LIMIT_WINDOW_SECONDS", "60")),
    }
