# Архитектура системы

Система реализована как клиент-серверный модульный монолит на FastAPI. Модель используется для регрессионной оценки ориентировочной цены квартиры.

## Компоненты

- **API Routes:** REST-контракт `POST /api/v1/predict`.
- **Pydantic Schemas:** типы, диапазоны и межполевая валидация запроса.
- **PredictionService:** оркестрация инференса, fallback и правило ручной проверки.
- **ModelInference:** преобразование признаков сохранённым препроцессором и вызов регрессора.
- **ModelRepository:** загрузка модели и препроцессора один раз на старте приложения.
- **Data Pipeline:** Pandera-контракт, очистка, временной split, encoding/scaling и сохранение Parquet.
- **Training:** обучение RandomForestRegressor и оценка MAE/RMSE/R².
- **JSON Logger:** JSONL в stdout с trace_id и latency.

## Поток подготовки данных

CSV → Pandera → очистка → сортировка по дате → train/test split → fit preprocess only on train → transform test → Parquet + preprocessor artifact → model training.

Временной split выбран, потому что цена недвижимости зависит от времени и модель должна проверяться на более поздних объявлениях. Препроцессор обучается только на train, что предотвращает утечку статистик из test.

## Поток инференса

HTTP Client → FastAPI Middleware (trace_id) → Pydantic → PredictionService → ModelInference → Preprocessor → Regressor → response. При исключении инференса возвращается явно помеченный эвристический ответ (`source=fallback_rule`) и включается `manual_review_required`.

## Train-Serving Skew

Обученный `artifacts/preprocessor.joblib` и регрессор `models/apartment_price_model.joblib` — согласованная пара артефактов. При обучении признаки тестовой выборки и при инференсе проходят через один и тот же сохранённый препроцессор. Препроцессор загружается один раз внутри FastAPI lifespan.

## Наблюдаемость

Каждый HTTP-запрос получает `trace_id`, который возвращается в заголовке `X-Trace-ID`, JSON-ответе и JSONL-логе. Логи пишутся в stdout, чтобы Docker и внешние системы сбора могли их читать.

## Mermaid: Context

```mermaid
flowchart LR
    User[Покупатель / агент недвижимости]
    Client[Веб-клиент]
    System[Apartment Price Prediction API]
    Listings[(Набор объявлений)]
    Artifacts[(Модель + препроцессор)]
    Observability[Логи / MLflow]
    User --> Client
    Client -->|HTTP JSON| System
    System -->|Прогноз + trace_id| Client
    Listings -->|Подготовка и обучение| System
    System --> Artifacts
    System -.-> Observability
```

## Mermaid: Component

```mermaid
flowchart TB
    Client[HTTP Client] --> API[FastAPI Routes]
    API --> Schema[Pydantic Schemas]
    Schema --> Service[PredictionService]
    Service --> Inference[ModelInference]
    Inference --> Prep[Saved Preprocessor]
    Prep --> Model[RandomForestRegressor]
    Service --> Fallback[Fallback Rule]
    Service -.-> Logger[JSONL Logger]
    Repo[ModelRepository] --> Prep
    Repo --> Model
    Lifespan[FastAPI Lifespan] --> Repo
```

## REST-контракт

### `POST /api/v1/predict` и `POST /predict`

Вход: `area_total`, `rooms`, `floor`, `floors_total`, `kitchen_area`, `metro_minutes`, `building_year`, `district`.

Выход: `request_id`, `trace_id`, `predicted_price`, `currency`, `model_version`, `source`, `latency_ms`, `manual_review_required`.

### `GET /health`

Возвращает `status=ok`, если API отвечает; поле `model_status` показывает `healthy` при загруженных артефактах или `degraded`, если доступен только fallback.

### `GET /metrics`

Возвращает базовые сведения о версии и доступности модели. Это учебный технический endpoint, не экспортёр Prometheus.

## ADR

Решения о стиле архитектуры, режиме инференса и хранении артефактов описаны в `docs/adr/`.
