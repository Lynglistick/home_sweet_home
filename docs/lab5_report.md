# Отчёт к ЛР № 5. Docker-контейнеризация ML-сервиса

## 1. Реализация

Сервис реализован на FastAPI и предназначен для прогнозирования стоимости квартиры по её характеристикам.

Артефакты модели `apartment_price_model.joblib` и препроцессора `preprocessor.joblib` загружаются один раз при запуске приложения через `lifespan`.

Dockerfile основан на `python:3.11-slim`. Установка зависимостей выполняется отдельным слоем до копирования исходного кода, что позволяет использовать кэш Docker при повторных сборках.

Контейнер запускается от непривилегированного пользователя `appuser`.

Файл `.dockerignore` исключает из контекста сборки:
- виртуальные окружения;
- Git и кэши Python;
- DVC-кэш;
- исходные и обработанные датасеты;
- тесты и локальные MLflow-логи.

## 2. Сборка и запуск

Перед сборкой необходимо убедиться в наличии обученной модели и препроцессора. При отсутствии артефактов выполняется подготовка данных и обучение:

```bash
python -m app.data.generate_dataset
python -m dvc repro
```

Сборка Docker-образа:

```bash
docker build -t apartment-price-predictor:v1.4.0 .
```

Для запуска контейнера задаются переменные окружения, необходимые для авторизации API:

```bash
export APP_DEMO_TOKEN="local-demo-token-change-me"

docker run -d -p 8000:8000 \
  --name apartment-price-api \
  -e APP_DEMO_TOKEN="$APP_DEMO_TOKEN" \
  -e APP_DEMO_CAN_PREDICT=true \
  apartment-price-predictor:v1.4.0
```

Контейнер предоставляет API на порту 8000.

## 3. Проверка API

### Проверка состояния сервиса

```bash
curl -i http://localhost:8000/health
```

Получен HTTP 200 OK. Ответ:

```json
{
  "status": "ok",
  "model_status": "healthy",
  "model_loaded": true,
  "fallback_enabled": true,
  "model_version": "1.4.0"
}
```

### Проверка прогнозирования

Пример корректного запроса:

```bash
curl -i -X POST http://localhost:8000/api/v1/predict \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer ${APP_DEMO_TOKEN}" \
  -d '{"area_total":56.5,"rooms":2,"floor":5,"floors_total":12,"kitchen_area":9.2,"metro_minutes":8,"building_year":2008,"district":"central"}'
```

### Проверка некорректных данных

Для проверки валидации передано некорректное значение поля `rooms`:

```bash
curl -i -X POST http://localhost:8000/api/v1/predict \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer ${APP_DEMO_TOKEN}" \
  -d '{"area_total":56.5,"rooms":"two","floor":5,"floors_total":12,"kitchen_area":9.2,"metro_minutes":8,"building_year":2008,"district":"central"}'
```

Получен HTTP 422 Unprocessable Entity. Pydantic обнаружил ошибку преобразования значения поля `rooms`. Сервер корректно обработал некорректный запрос без внутренней ошибки HTTP 500.

## 4. Автоматизированное тестирование

Для проверки контейнера реализованы интеграционные Smoke Tests:

```bash
export RUN_CONTAINER_TESTS=1
python -m pytest tests/test_container.py -v
```

Для тестирования необходимо также задать `APP_DEMO_TOKEN` со значением, совпадающим с токеном запущенного контейнера.

Результат выполнения:

| Тест | Результат |
|---|---|
| `test_container_health` | PASSED |
| `test_container_predict` | PASSED |

Итог: **2 passed in 0.65s**.

Тесты проверяют доступность API и возможность выполнения прогноза через контейнер.

## 5. Результаты сборки и проверки

В ходе выполнения лабораторной работы получены следующие результаты:

| Показатель | Результат |
|---|---:|
| Базовый образ | python:3.11-slim |
| Docker-образ | apartment-price-predictor |
| Версия образа | v1.4.0 |
| Переданный контекст сборки | 11.50 MB |
| Content Size | 177 MB |
| Disk Usage | 776 MB |
| Статус контейнера | healthy |
| Проверка `/health` | HTTP 200 |
| Проверка некорректного запроса | HTTP 422 |
| Smoke Tests | 2/2 успешно |

Модель успешно загрузилась внутри контейнера (`model_loaded: true`). API доступен через проброшенный порт 8000.

Возможность работы fallback-механизма предусмотрена архитектурой сервиса и обозначается в ответе API соответствующим источником прогноза.

## 6. Вывод

В результате лабораторной работы выполнена контейнеризация ML-сервиса с использованием Docker.

Подготовлен Dockerfile на основе `python:3.11-slim`, настроен `.dockerignore`, собран версионный Docker-образ и запущен контейнер с пробросом сетевого порта.

Работоспособность сервиса подтверждена проверкой `/health`, автоматическими Smoke Tests и проверкой обработки некорректных входных данных.

Контейнер успешно выполняет прогнозирование с использованием обученной модели и отдельного препроцессора.

## 7. Скриншоты

Подтверждения выполнения лабораторной работы находятся в `docs/screenshots/lab5/`:

- `01docker.jpg` — сборка и размер Docker-образа.
- `02docker.jpg` — запущенный контейнер и проверка `/health`.
- `03docker.jpg` — результаты Smoke Tests.
- `04docker.jpg` — проверка валидации HTTP 422.