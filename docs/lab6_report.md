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
Статус GitHub Actions, размер Docker-образа и результаты smoke-тестирования заполняются после запуска workflow в собственном GitHub-репозитории. До публикации workflow эти результаты нельзя считать подтверждёнными.
