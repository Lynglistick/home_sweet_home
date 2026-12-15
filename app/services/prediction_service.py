"""Business service joining model inference, fallback and response metadata."""

from datetime import datetime, timezone
import math
from time import perf_counter
from uuid import uuid4

from app.api.schemas import PredictionRequest, PredictionResponse
from app.core.config import CURRENCY, FALLBACK_PRICE_PER_SQM
from app.core.logger import get_json_logger
from app.ml.inference import ModelInference

logger = get_json_logger()


class PredictionService:
    def __init__(self, model, preprocessor, model_version: str):
        self.model = model
        self.preprocessor = preprocessor
        self.inference = ModelInference(model, preprocessor)
        self.model_version = model_version

    @property
    def model_available(self) -> bool:
        return self.model is not None and self.preprocessor is not None

    @staticmethod
    def _fallback_estimate(request: PredictionRequest) -> float:
        # Прозрачная учебная эвристика; она не является рыночной оценкой.
        return max(request.area_total * FALLBACK_PRICE_PER_SQM, 1.0)

    def predict(
        self,
        request: PredictionRequest,
        trace_id: str | None = None,
    ) -> PredictionResponse:
        started_at = perf_counter()
        correlation_id = trace_id or str(uuid4())
        source = "model"
        failure_reason = None
        try:
            price = float(self.inference.predict_price(request.model_dump()))
            if not math.isfinite(price) or price <= 0:
                raise ValueError("Модель вернула некорректную стоимость")
        except Exception as exc:  # Fail-safe is explicit in source and manual_review_required.
            source = "fallback_rule"
            failure_reason = type(exc).__name__
            price = self._fallback_estimate(request)

        latency_ms = round((perf_counter() - started_at) * 1000, 2)
        manual_review = source == "fallback_rule" or request.area_total > 180
        response = PredictionResponse(
            request_id=correlation_id,
            trace_id=correlation_id,
            predicted_price=round(price, 2),
            currency=CURRENCY,
            model_version=self.model_version,
            source=source,
            latency_ms=latency_ms,
            manual_review_required=manual_review,
            timestamp_utc=datetime.now(timezone.utc),
        )
        extra_data = {
            "trace_id": correlation_id,
            "model_version": self.model_version,
            "source": source,
            "latency_ms": latency_ms,
            "manual_review_required": manual_review,
        }
        if failure_reason:
            extra_data["fallback_reason"] = failure_reason
        logger.info("prediction_completed", extra={"extra_data": extra_data})
        return response
