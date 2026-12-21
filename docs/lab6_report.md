# Отчёт к ЛР № 6. CI/CD, JSON-логирование и Model Card

## CI/CD
`.github/workflows/ml-ci-cd.yml` запускается при push и pull request в `main`. Workflow устанавливает Python 3.11 и зависимости, создаёт воспроизводимый демонстрационный датасет, запускает `dvc repro`, тесты, собирает Docker-образ с версионным тегом и проводит smoke-тест запущенного контейнера.

## Тестирование
- `tests/test_api.py` — успешный запрос, контракт HTTP 422, health endpoint и метаданные ответа.
- `tests/test_data_contract.py` — положительный и отрицательные сценарии Pandera.
- `tests/test_resilience.py` — отсутствие модели и runtime-сбой.
- `tests/test_container.py` — smoke-тест уже запущенного Docker-контейнера.
- `tests/test_logging.py` — корректность JSONL-записи.

## Логирование и трассировка
`app/core/logger.py` форматирует записи как отдельные JSON-объекты в stdout. Middleware создаёт `trace_id` на каждый HTTP-запрос, возвращает его в заголовке `X-Trace-ID`; тот же идентификатор включён в ответ `/predict` и JSON-лог.

## Fallback
Если модель или препроцессор недоступны либо инференс завершается ошибкой, применяется простая эвристика `area_total * FALLBACK_PRICE_PER_SQM`. В ответе `source` равен `fallback_rule`, `manual_review_required` равен `true`. Это резервная демонстрационная оценка, а не сопоставимая по качеству замена модели.

## Model Card
`MODEL_CARD.md` содержит пять обязательных разделов: Model Details, Intended Use, Factors & Data, Metrics & Evaluation, Caveats & Limitations. Фактические MAE, RMSE и R² записываются при обучении в `data/processed/training_metrics.json` и MLflow.

## Результаты

### CI/CD

GitHub Actions успешно выполнил workflow
`Apartment Price ML CI/CD #19` для коммита `c653c2e`.

Job `test-build-smoke` завершился со статусом `success`.
Общее время выполнения — 1 минута 46 секунд.

Успешно выполнены следующие этапы:
- установка Python 3.11 и зависимостей;
- генерация демонстрационного датасета;
- выполнение DVC pipeline;
- линтинг Python-кода;
- unit-, API- и contract-тесты;
- frontend-тесты;
- сборка Docker-образа;
- запуск контейнера и Smoke Tests.

### Логирование и трассировка

Проверено сквозное использование `trace_id`.

Для тестового запроса получен идентификатор:
`1f74328d-a8db-4804-975e-c58321c47932`.

Тот же идентификатор найден в Docker logs.
Запись успешно разобрана стандартным модулем Python `json`
и признана валидным JSON.

Источник прогноза — `model`, версия модели — `1.4.0`.

### Fallback

Тесты `tests/test_resilience.py` завершились успешно:

- `test_missing_model_uses_explicit_fallback` — PASSED;
- `test_runtime_model_failure_activates_fallback` — PASSED.

Итог: 2 passed.

### API-документация

Swagger UI доступен по адресу
`http://localhost:8000/docs`.

Проверено наличие endpoints:
- `POST /api/v1/predict`;
- `GET /health`;
- `GET /ready`;
- `GET /metrics`.

### Вывод

Реализованы и проверены автоматизированный CI/CD,
структурированное JSONL-логирование, сквозной trace_id,
резервный механизм Fallback и документация REST API.

Инженерный паспорт модели `MODEL_CARD.md` содержит
пять обязательных разделов и фактические метрики
регрессионной модели.
