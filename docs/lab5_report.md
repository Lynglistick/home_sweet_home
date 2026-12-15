# Отчёт к ЛР № 5. Docker-контейнеризация ML-сервиса

## Реализация
Сервис реализован на FastAPI. Артефакты препроцессора и регрессора загружаются один раз внутри `lifespan` при старте приложения. Dockerfile основан на `python:3.11-slim`; зависимости копируются и устанавливаются до исходного кода для повторного использования build cache. Контейнер запускается от непривилегированного пользователя.

`.dockerignore` исключает Git, виртуальные окружения, DVC-кэш, исходные и обработанные датасеты, тесты и локальные MLflow-логи из контекста сборки.

## Сборка и запуск
Перед сборкой необходимо получить обученные артефакты. Docker-образ устанавливает только runtime-зависимости из `requirements.txt`; DataOps- и тестовые инструменты остаются в `requirements-dev.txt`.

```bash
python -m app.data.generate_dataset
dvc repro

docker build -t apartment-price-predictor:v1.4.0 .
docker run -d -p 8000:8000 --name apartment-price-api apartment-price-predictor:v1.4.0
```

## Проверка

```bash
curl http://localhost:8000/health
curl -X POST http://localhost:8000/api/v1/predict \
  -H "Content-Type: application/json" \
  -d '{"area_total":56.5,"rooms":2,"floor":5,"floors_total":12,"kitchen_area":9.2,"metro_minutes":8,"building_year":2008,"district":"central"}'

RUN_CONTAINER_TESTS=1 python -m pytest tests/test_container.py -v
```

В Windows PowerShell переменную окружения можно задать перед запуском pytest через `$env:RUN_CONTAINER_TESTS = "1"`.

## Проверяемые условия
`GET /health` сообщает о доступности API и отдельно отражает состояние модели; `POST /predict` (также доступен `/api/v1/predict`) возвращает версию модели и источник результата. Smoke-тесты проверяют доступность контейнера и выполнение запроса. При отсутствующей модели сервис переходит в явно помеченный fallback-режим.

## Результаты сборки
Размер итогового образа и фактический результат smoke-тестов зависят от окружения и подтверждаются локальной сборкой Docker. Они не заявляются заранее.
