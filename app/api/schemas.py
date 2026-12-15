"""Pydantic contracts for apartment-price prediction."""

from datetime import datetime, timezone
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class PredictionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)

    area_total: float = Field(gt=10, le=500, description="Общая площадь квартиры, м²")
    rooms: int = Field(ge=1, le=10, description="Количество комнат")
    floor: int = Field(ge=1, le=100, description="Этаж квартиры")
    floors_total: int = Field(ge=1, le=100, description="Этажность дома")
    kitchen_area: float = Field(gt=0, le=100, description="Площадь кухни, м²")
    metro_minutes: int = Field(ge=0, le=180, description="Время до метро, минут")
    building_year: int = Field(ge=1800, le=2100, description="Год постройки")
    district: Literal["central", "north", "south", "west", "east"] = Field(
        description="Категория района"
    )

    @model_validator(mode="after")
    def check_consistency(self) -> "PredictionRequest":
        if self.floor > self.floors_total:
            raise ValueError("floor не может быть больше floors_total")
        if self.kitchen_area >= self.area_total:
            raise ValueError("kitchen_area должна быть меньше area_total")
        return self


class PredictionResponse(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)

    request_id: str = Field(min_length=1)
    trace_id: str = Field(min_length=1)
    predicted_price: float = Field(gt=0, description="Оценка стоимости, RUB")
    currency: Literal["RUB"] = "RUB"
    model_version: str = Field(min_length=1)
    source: Literal["model", "fallback_rule"]
    latency_ms: float = Field(ge=0)
    manual_review_required: bool
    timestamp_utc: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    @model_validator(mode="after")
    def check_response_consistency(self) -> "PredictionResponse":
        if self.request_id != self.trace_id:
            raise ValueError("request_id и trace_id должны совпадать")
        if self.timestamp_utc.tzinfo is None:
            raise ValueError("timestamp_utc должен содержать часовой пояс")
        if self.source == "fallback_rule" and not self.manual_review_required:
            raise ValueError("Резервная оценка должна требовать ручной проверки")
        return self
