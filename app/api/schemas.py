from typing import Literal

from pydantic import BaseModel, Field, model_validator


class PredictionRequest(BaseModel):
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
    def check_consistency(self):
        if self.floor > self.floors_total:
            raise ValueError("floor не может быть больше floors_total")
        if self.kitchen_area >= self.area_total:
            raise ValueError("kitchen_area должна быть меньше area_total")
        return self


class PredictionResponse(BaseModel):
    request_id: str
    trace_id: str
    predicted_price: float = Field(gt=0)
    currency: str = "RUB"
    model_version: str
    source: Literal["model", "fallback_rule"]
    latency_ms: float = Field(ge=0)
    manual_review_required: bool
