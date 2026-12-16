# AI System: предсказание цены квартиры по её параметрам

Учебный проект по проектированию, разработке и эксплуатации ML-системы. Репозиторий объединяет лабораторные работы № 2–8: архитектуру AI-системы, ML-компонент, Data Pipeline/DataOps, Docker-контейнеризацию, CI/CD, структурированное логирование, отказоустойчивость, REST API с управлением доступом и пользовательское приложение на Streamlit.

> **Ограничение модели.** Для проекта используется синтетический демонстрационный набор данных. Модель и резервное правило предназначены для демонстрации инженерного процесса, а не для определения реальной рыночной стоимости квартиры. Не используйте результат как официальную оценку недвижимости или единственное основание для финансовых и юридических решений.

## Содержание

- [Функциональность](#функциональность)
- [Параметры квартиры](#параметры-квартиры)
- [Архитектура](#архитектура)
- [Быстрый запуск](#быстрый-запуск)
- [REST API и безопасность — ЛР 7](#rest-api-и-безопасность--лр-7)
- [Пользовательский интерфейс — ЛР 8](#пользовательский-интерфейс--лр-8)
- [Подготовка данных и обучение](#подготовка-данных-и-обучение)
- [Тестирование и CI/CD](#тестирование-и-cicd)
- [Docker](#docker)
- [MLflow и Model Card](#mlflow-и-model-card)
- [Структура репозитория](#структура-репозитория)

## Функциональность

Система принимает характеристики квартиры и возвращает прогноз стоимости в рублях. Основной маршрут API — `POST /api/v1/predict`; маршрут `POST /predict` оставлен как совместимый alias. Входные данные проверяются Pydantic, прогноз выполняется backend-сервисом с использованием сохранённой модели scikit-learn и отдельного препроцессора.

В проект входят:

- воспроизводимый конвейер данных на DVC и проверка контракта данных через Pandera;
- хронологическое разделение обучающей и тестовой выборок и защита от Data Leakage;
- обучение `RandomForestRegressor`, расчёт MAE/RMSE/R² и журналирование в MLflow;
- FastAPI REST API с Bearer-аутентификацией, проверкой разрешения на прогнозирование и ограничением частоты запросов;
- `/health`, `/ready` и `/metrics` для проверки состояния сервиса;
- резервный режим с явным обозначением `source=fallback_rule` и флагом `manual_review_required`;
- Streamlit-интерфейс, отдельный HTTP-клиент, проверка ответа, обработка ошибок, история текущего сеанса и экспорт CSV;
- Docker, автоматические тесты и GitHub Actions.

## Параметры квартиры

| Поле | Тип | Описание |
|---|---|---|
| `area_total` | float | Общая площадь, м²; больше 10 и не более 500 |
| `rooms` | int | Количество комнат: от 1 до 10 |
| `floor` | int | Этаж квартиры: от 1 до этажности дома |
| `floors_total` | int | Этажность дома: от 1 до 100 |
| `kitchen_area` | float | Площадь кухни, м²; больше 0 и меньше общей площади |
| `metro_minutes` | int | Время до метро, минут: от 0 до 180 |
| `building_year` | int | Год постройки: от 1800 до 2100 |
| `district` | str | Категория района: `central`, `north`, `south`, `west`, `east` |

Целевая переменная обучающей выборки — `price`.

## Архитектура

Используется клиент-серверная архитектура. Streamlit отвечает за пользовательский интерфейс и отправляет HTTP-запросы через `frontend/api_client.py`. FastAPI выполняет аутентификацию, проверку разрешений и квоты, после чего передаёт запрос в `PredictionService`. Модель и препроцессор остаются на backend и не загружаются во frontend.

```mermaid
flowchart TD
  A[CSV: объявления квартир] --> B[Pandera: контракт данных]
  B --> C[Очистка и временное разделение]
  C --> D[Препроцессор: fit только на train]
  D --> E[Train/Test Parquet]
  E --> F[RandomForestRegressor]
  D --> G[preprocessor.joblib]
  F --> H[model.joblib]
  G --> I[FastAPI]
  H --> I
  U[Браузер пользователя] --> S[Streamlit frontend]
  S --> C1[frontend/api_client.py]
  C1 -->|HTTP + Bearer| I
  I --> A1[Аутентификация и разрешения]
  A1 --> R[Rate limiter]
  R --> P[PredictionService]
  P --> M[Модель или fallback]
  M --> J[Проверенный JSON-ответ]
  J --> S
```

Дополнительное описание архитектуры и ADR находятся в `docs/architecture.md` и `docs/adr/`.

## Быстрый запуск

Подробная инструкция для Windows/Git Bash и PowerShell приведена в [`README_LR7_LR8.md`](README_LR7_LR8.md). Основной сценарий состоит из следующих шагов:

1. Создать виртуальное окружение и установить backend- и frontend-зависимости.
2. Создать демонстрационный набор и выполнить `dvc repro`, чтобы получить обученную модель и препроцессор.
3. В первом терминале задать `APP_DEMO_TOKEN` и запустить FastAPI.
4. Во втором терминале задать `API_TOKEN` с тем же значением и запустить Streamlit.
5. Открыть локальный адрес Streamlit, который появится в терминале (обычно `http://localhost:8501`).

**Важно:** `APP_DEMO_TOKEN` и `API_TOKEN` — настройки двух разных процессов. Значения должны совпадать, но их необходимо задать отдельно в каждом терминале. Не публикуйте реальный токен в Git, скриншотах или отчётах.

## REST API и безопасность — ЛР 7

Основной маршрут:

```http
POST /api/v1/predict
Authorization: Bearer <APP_DEMO_TOKEN>
Content-Type: application/json
```

Совместимый alias: `POST /predict`.

Пример запроса из Git Bash:

```bash
curl -X POST "http://127.0.0.1:8000/api/v1/predict" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer ${APP_DEMO_TOKEN}" \
  -d '{"area_total":56.5,"rooms":2,"floor":5,"floors_total":12,"kitchen_area":9.2,"metro_minutes":8,"building_year":2008,"district":"central"}'
```

Ответ включает `request_id`, `trace_id`, `predicted_price`, `currency`, `model_version`, `source`, `latency_ms`, `manual_review_required` и `timestamp_utc`. Источник `model` означает прогноз модели, `fallback_rule` — резервное учебное правило.

| HTTP-код | Значение |
|---|---|
| `200` | Прогноз сформирован; поле `source` показывает, использовалась ли модель или fallback |
| `401` | Bearer-токен отсутствует или недействителен |
| `403` | Токен принят, но клиенту запрещено прогнозирование |
| `422` | Входные характеристики не прошли проверку |
| `429` | Исчерпана квота; время до повтора указано в `Retry-After` |
| `503` | Не настроены учётные данные или сервис/модель не готовы |

Мониторинговые маршруты:

- `GET /health` — проверка работоспособности процесса; сама по себе не гарантирует готовность модели.
- `GET /ready` — проверка готовности модели и препроцессора; при их недоступности возвращает `503`.
- `GET /metrics` — минимальная информация о версии модели, её доступности и настройках лимита.
- `GET /docs` — Swagger UI с описанием API и Bearer-схемой.

Лимитер использует скользящее окно в памяти одного процесса. По умолчанию разрешено 60 запросов за 60 секунд. Настройки: `RATE_LIMIT_REQUESTS` и `RATE_LIMIT_WINDOW_SECONDS`. Это учебная реализация, а не распределённая защита от DDoS; для демонстрации запускайте один worker.

## Пользовательский интерфейс — ЛР 8

Интерфейс находится в `frontend/app.py`. Он позволяет ввести параметры квартиры, отправить их в FastAPI и увидеть проверенный ответ. `frontend/api_client.py` отделяет сетевой обмен от отображения; `frontend/response_validation.py` проверяет структуру и согласованность ответа.

Интерфейс показывает цену, валюту, источник, версию модели, идентификатор обращения, длительность и время ответа. Резервный режим визуально выделяется и сопровождается предупреждением о необходимости ручной проверки. Ошибки авторизации, валидации, лимита, недоступности и таймаута не превращаются в фиктивный прогноз.

История хранится только в текущем сеансе Streamlit и ограничена последними 100 обращениями. Её можно очистить или скачать в CSV. Токен и заголовки авторизации в историю и экспорт не включаются.

## Подготовка данных и обучение

Рекомендуемая версия для воспроизводимого окружения — Python 3.11 (та же версия используется в Docker и GitHub Actions).

### 1. Установка окружения

```bash
python -m venv .venv
```

Активация в Git Bash на Windows:

```bash
source .venv/Scripts/activate
```

Активация в Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

Linux/macOS:

```bash
source .venv/bin/activate
```

Установка зависимостей из корня проекта:

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements-dev.txt
python -m pip install -r frontend/requirements.txt
```

`requirements.txt` содержит runtime-зависимости backend. `requirements-dev.txt` добавляет DVC, MLflow, Pandera и инструменты тестирования. `frontend/requirements.txt` содержит Streamlit и клиентские зависимости.

### 2. Создание демонстрационного набора

```bash
python -m app.data.generate_dataset
```

Создаётся `data/raw/apartments.csv` с фиксированным seed. Данные синтетические и генерируются локально.

### 3. Подготовка данных и обучение

```bash
dvc repro
```

Конвейер выполняет проверку и подготовку данных, обучает `RandomForestRegressor`, рассчитывает метрики MAE/RMSE/R² и сохраняет модель `models/apartment_price_model.joblib` и препроцессор `artifacts/preprocessor.joblib`.

Если модель и препроцессор уже созданы и не требуется переобучение, повторно выполнять генерацию данных и `dvc repro` перед каждым запуском интерфейса не нужно.

## Тестирование и CI/CD

Запуск backend-тестов:

```bash
python -m pytest tests/ -v
```

Запуск frontend-тестов:

```bash
python -m pytest tests_frontend/ -v
```

Проверка стиля:

```bash
python -m ruff check app tests frontend tests_frontend
```

GitHub Actions workflow `.github/workflows/ml-ci-cd.yml` запускается при push и pull request в `main`. Он устанавливает зависимости, генерирует демонстрационные данные, выполняет `dvc repro`, запускает backend- и frontend-тесты, собирает Docker-образ и выполняет smoke-тесты контейнера. Фактический результат конкретного запуска доступен во вкладке **Actions** репозитория.

## Docker

Dockerfile собирает backend API. Перед сборкой необходимо получить обученные артефакты (`models/apartment_price_model.joblib` и `artifacts/preprocessor.joblib`) с помощью `dvc repro`.

```bash
docker build -t apartment-price-predictor:v1.4.0 .
docker run --rm -p 8000:8000 \
  -e APP_DEMO_TOKEN="local-demo-token-change-me" \
  -e APP_DEMO_CAN_PREDICT="true" \
  apartment-price-predictor:v1.4.0
```

После запуска API будет доступен на `http://127.0.0.1:8000`. Проверить его можно через `/health`, `/ready` и `/docs`. Для подключения локального Streamlit используйте `API_URL=http://127.0.0.1:8000` и `API_TOKEN` со значением, совпадающим с `APP_DEMO_TOKEN` контейнера.

## MLflow и Model Card

Для просмотра экспериментов запустите:

```bash
mlflow ui
```

Откройте `http://127.0.0.1:5000`. В MLflow сохраняются параметры, метрики, отчёт валидации и артефакты конвейера. Паспорт модели находится в `MODEL_CARD.md`; результаты обучения записываются в `data/processed/training_metrics.json`.

## Структура репозитория

```text
.
├── .github/workflows/ml-ci-cd.yml
├── app/
│   ├── api/                 # Маршруты, схемы и зависимости API
│   ├── core/                # Конфигурация, безопасность, лимитер, логирование
│   ├── data/                # Генерация данных, контракты и pipeline
│   ├── ml/                  # Обучение и инференс
│   ├── repositories/        # Загрузка артефактов модели
│   ├── services/            # PredictionService
│   └── main.py
├── artifacts/               # Препроцессор (результат DVC pipeline)
├── data/                    # DVC-указатель, обработанные данные и метрики
├── docs/                    # Архитектура, ADR, отчёты и протоколы ЛР 3–8
├── frontend/
│   ├── app.py               # Streamlit UI
│   ├── api_client.py        # HTTP-клиент
│   ├── response_validation.py
│   └── requirements.txt
├── models/                  # Сохранённая ML-модель
├── tests/                   # Backend, API, безопасность и container smoke tests
├── tests_frontend/          # Тесты клиентского слоя
├── Dockerfile
├── MODEL_CARD.md
├── README.md
├── README_LR7_LR8.md
├── dvc.yaml
├── dvc.lock
├── params.yaml
├── requirements.txt
└── requirements-dev.txt
```

## Материалы по лабораторным

- ЛР 2: `docs/architecture.md`, `docs/adr/`.
- ЛР 3: `docs/lab3_report.md`, `tests/test_api.py`.
- ЛР 4: `docs/lab4_report.md`, `app/data/`, `dvc.yaml`, `params.yaml`.
- ЛР 5: `docs/lab5_report.md`, `Dockerfile`, `.dockerignore`, `tests/test_container.py`.
- ЛР 6: `docs/lab6_report.md`, `.github/workflows/`, `MODEL_CARD.md`, `tests/test_resilience.py`.
- ЛР 7: `docs/lab7_report.md`, `docs/lab7_test_results.md`, `app/core/security.py`, `app/core/rate_limiter.py`.
- ЛР 8: `docs/lab8_report.md`, `docs/lab8_test_results.md`, `frontend/`, `tests_frontend/`.
