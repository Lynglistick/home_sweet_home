"""Client-side validation for the API response contract."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class PredictionData(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)

    predicted_price: float = Field(gt=0)
    currency: Literal["RUB"]
    model_version: str = Field(min_length=1)
    source: Literal["model", "fallback_rule"]
    latency_ms: float = Field(ge=0)
    manual_review_required: bool
    timestamp_utc: datetime
    request_id: str = Field(min_length=1)
    trace_id: str = Field(min_length=1)

    @model_validator(mode="after")
    def check_consistency(self) -> "PredictionData":
        if self.request_id != self.trace_id:
            raise ValueError("request_id и trace_id не совпадают")
        if self.timestamp_utc.tzinfo is None:
            raise ValueError("timestamp_utc должен содержать часовой пояс")
        if self.source == "fallback_rule" and not self.manual_review_required:
            raise ValueError("Резервная оценка должна требовать ручной проверки")
        return self
