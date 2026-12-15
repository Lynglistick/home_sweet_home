# AI System: Предсказание цены квартиры по её параметрам

Учебный проект по проектированию, разработке и эксплуатации ML-системы. Репозиторий объединяет требования ЛР № 2–6: архитектура AI-системы, изолированный ML-компонент, Data Pipeline/DataOps, Docker-контейнеризация, CI/CD, структурированное логирование, отказоустойчивость и Model Card.

> **Важное ограничение:** демонстрационный датасет синтетический. Модель и fallback нужны для демонстрации инженерного процесса, а не для определения реальной рыночной стоимости квартиры. Не используйте такие оценки как единственное основание для финансовых или юридических решений.

## Содержание

- [Функциональность](#функциональность)
- [Параметры квартиры](#параметры-квартиры)
- [Архитектура](#архитектура)
- [Подготовка данных и обучение](#подготовка-данных-и-обучение--лр-4)
- [Локальный запуск API](#локальный-запуск-api)
- [Docker](#docker--лр-5)
- [Тестирование и CI/CD](#тестирование-и-cicd--лр-6)
- [MLflow](#mlflow)
- [Структура репозитория](#структура-репозитория)

## Функциональность

Сервис принимает характеристики квартиры и возвращает прогноз цены в RUB. Основной endpoint — `POST /api/v1/predict`; для совместимости с формулировкой ЛР 5 также доступен alias `POST /predict`. Валидация выполняется Pydantic, инференс — сохранённой scikit-learn-моделью и отдельным сохранённым препроцессором.

Система включает:
- версионируемый конвейер данных на DVC;
- контракт исходных данных на Pandera;
- хронологическое разделение train/test и защиту от Data Leakage;
- журналирование параметров, метрик и артефактов в MLflow;
- JSONL-логи в stdout и сквозной `trace_id`;
- fallback-эвристику на случай недоступности или сбоя модели;
- Dockerfile, `.dockerignore`, Smoke Tests и GitHub Actions.

## Параметры квартиры

| Поле | Тип | Описание |
|---|---|---|
| `area_total` | float | Общая площадь, м² |
| `rooms` | int | Количество комнат |
| `floor` | int | Этаж квартиры |
| `floors_total` | int | Этажность дома |
| `kitchen_area` | float | Площадь кухни, м² |
| `metro_minutes` | int | Время до метро, минут |
| `building_year` | int | Год постройки |
| `district` | str | Категория района: `central`, `north`, `south`, `west`, `east` |

Целевая переменная обучающей выборки — `price`.

## Архитектура

Используется клиент-серверный модульный монолит на FastAPI. Внутренние модули разделены по ответственности: API, схемы, сервис бизнес-логики, инференс, репозиторий артефактов, конвейер данных и обучение модели.

```mermaid
flowchart TD
  A[CSV: объявления квартир] --> B[Pandera: контракт данных]
  B --> C[Очистка и временной split]
  C --> D[Preprocessor: fit только на train]
  D --> E[Train/Test Parquet]
  E --> F[RandomForestRegressor]
  D --> G[preprocessor.joblib]
  F --> H[model.joblib]
  G --> I[FastAPI lifespan]
  H --> I
  J[HTTP Client] --> K[Pydantic /api/v1/predict]
  K --> L[PredictionService]
  I --> L
  L --> M[Прогноз или fallback]
  M --> N[JSON Response + trace_id]
  L -.-> O[JSONL stdout]
```

Дополнительное описание и диаграммы ЛР № 2 находятся в `docs/architecture.md` и `docs/adr/`.

## Подготовка данных и обучение — ЛР 4

Требуется Python 3.11.

### 1. Установка окружения

```bash
python -m venv .venv
```

Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

Linux/macOS:

```bash
source .venv/bin/activate
```

```bash
python -m pip install --upgrade pip
pip install -r requirements-dev.txt
```

`requirements.txt` содержит только runtime-зависимости для контейнера; `requirements-dev.txt` добавляет Pandera, DVC, MLflow, PyArrow и тестовые инструменты.

### 2. Создание демонстрационного набора

```bash
python -m app.data.generate_dataset
```

Создаётся `data/raw/apartments.csv` с фиксированным seed. Файл малый и генерируется локально, поэтому он не хранится в Git. DVC-указатель находится в `data/raw/apartments.csv.dvc`. Для другого набора данных замените CSV и обновите DVC-версию командой `dvc add data/raw/apartments.csv`.

### 3. Запуск воспроизводимого конвейера

```bash
dvc repro
```

Конвейер выполняет два этапа:

1. `prepare_data` — проверка Pandera, удаление дубликатов, хронологическое разбиение, fit/transform препроцессора, сохранение Parquet и `artifacts/preprocessor.joblib`.
2. `train_model` — обучение RandomForestRegressor, расчёт MAE/RMSE/R², сохранение `models/apartment_price_model.joblib`.

`fit` препроцессора выполняется только на train. На test применяется только `transform`, а при запросе API используется тот же сохранённый препроцессор.

### 4. Отслеживание данных

Для локального воспроизводимого запуска DVC использует `dvc.yaml` и `dvc.lock`. При командной работе можно добавить удалённое DVC-хранилище, не публикуя его URI с секретами:

```bash
dvc remote add -d storage <URL_ХРАНИЛИЩА>
dvc push
```

Команда `dvc add data/raw/apartments.csv` обновляет DVC-указатель после замены набора. Для синтетического демо можно снова вызвать генератор, затем `dvc add` и `dvc repro`.

## Локальный запуск API

После `dvc repro` запустите:

```bash
uvicorn app.main:app --reload
```

Swagger UI: http://127.0.0.1:8000/docs

### Проверка состояния

```bash
curl http://127.0.0.1:8000/health
```

### Пример предсказания

```bash
curl -X POST http://127.0.0.1:8000/api/v1/predict \
  -H "Content-Type: application/json" \
  -d '{"area_total":56.5,"rooms":2,"floor":5,"floors_total":12,"kitchen_area":9.2,"metro_minutes":8,"building_year":2008,"district":"central"}'
```

В ответе содержатся `predicted_price`, `currency`, `model_version`, `source`, `trace_id`, `latency_ms` и `manual_review_required`. `source=model` означает ответ ML-модели. `source=fallback_rule` означает резервную эвристику.

## Fallback и логирование — ЛР 6

При отсутствии артефактов или ошибке во время инференса API не выдаёт фиктивный «модельный» результат. Включается простая эвристика `area_total * 180000`; ответ получает `source=fallback_rule` и `manual_review_required=true`. Такая эвристика служит только для демонстрации отказоустойчивости и не заменяет рыночную оценку.

Каждому запросу присваивается UUID `trace_id`. Он возвращается в JSON и заголовке `X-Trace-ID`, а также записывается в JSONL-лог в stdout. В лог не записываются все входные параметры квартиры.

## Docker — ЛР 5

Перед сборкой образа должны быть обучены модель и препроцессор (`dvc repro`).

```bash
docker build -t apartment-price-predictor:v1.4.0 .
docker run -d -p 8000:8000 --name apartment-price-api apartment-price-predictor:v1.4.0
```

Проверка:

```bash
curl http://localhost:8000/health
```

Smoke-тесты запущенного контейнера:

```bash
RUN_CONTAINER_TESTS=1 python -m pytest tests/test_container.py -v
```

PowerShell:

```powershell
$env:RUN_CONTAINER_TESTS = "1"
python -m pytest tests/test_container.py -v
```

Остановка:

```bash
docker rm -f apartment-price-api
```

## Тестирование и CI/CD — ЛР 6

Локально: `python -m pytest tests/ -v`. Проверка стиля: `ruff check app tests`.

Workflow `.github/workflows/ml-ci-cd.yml` автоматически при push и pull request в `main`:
1. устанавливает Python 3.11 и зависимости;
2. генерирует тот же демонстрационный CSV;
3. запускает `dvc repro`;
4. выполняет unit-, API-, data-contract- и resilience-тесты;
5. собирает Docker-образ с версионным и commit-тегами;
6. запускает контейнер и выполняет smoke-тесты.

После публикации проекта на GitHub откройте вкладку **Actions** — там будут фактические результаты прогона. До выполнения workflow статус прохождения CI не предполагается.

## MLflow

Конвейер создаёт два эксперимента: `apartment-price-data-pipeline` и `apartment-price-model-training`. Для просмотра:

```bash
mlflow ui
```

Откройте http://127.0.0.1:5000. В MLflow логируются параметры, метрики, отчёт валидации и артефакты препроцессора/модели.

## Model Card

Паспорт модели с пятью обязательными разделами находится в `MODEL_CARD.md`. Метрики MAE/RMSE/R² записываются при обучении в `data/processed/training_metrics.json`.

## Структура репозитория

```text
.
├── .github/workflows/ml-ci-cd.yml
├── .dvc/config
├── dvc.yaml
├── dvc.lock
├── params.yaml
├── app/
│   ├── api/{routes.py,schemas.py}
│   ├── core/{config.py,logger.py}
│   ├── data/{contracts.py,generate_dataset.py,pipeline.py}
│   ├── ml/{inference.py,train.py}
│   ├── repositories/model_repository.py
│   ├── services/prediction_service.py
│   └── main.py
├── artifacts/                 # preprocessor.joblib (DVC output)
├── data/
│   ├── raw/apartments.csv.dvc
│   └── processed/              # Parquet + отчёты (DVC outputs)
├── docs/                       # architecture, ADR, отчёты ЛР 3–6
├── models/                     # apartment_price_model.joblib
├── tests/                      # API, contract, fallback, logging, container
├── Dockerfile
├── .dockerignore
├── MODEL_CARD.md
├── requirements.txt
└── requirements-dev.txt
```

## Материалы по лабораторным

- ЛР 2: `docs/architecture.md`, `docs/adr/`.
- ЛР 3: `docs/lab3_report.md`, `tests/test_api.py`.
- ЛР 4: `docs/lab4_report.md`, `app/data/`, `dvc.yaml`, `params.yaml`.
- ЛР 5: `docs/lab5_report.md`, `Dockerfile`, `.dockerignore`, `tests/test_container.py`.
- ЛР 6: `docs/lab6_report.md`, `.github/workflows/`, `MODEL_CARD.md`, `app/core/logger.py`, `tests/test_resilience.py`.

## ЛР 7 и ЛР 8

Подробная инструкция по запуску защищённого API и Streamlit UI: `README_LR7_LR8.md`. Отчёты и протоколы: `docs/lab7_report.md`, `docs/lab8_report.md`, `docs/lab7_test_results.md`, `docs/lab8_test_results.md`.
