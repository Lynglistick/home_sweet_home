[# Дополнение к home_sweet_home: ЛР 7 и ЛР 8

## 1. Что добавлено

- FastAPI Bearer authentication с различением 401/403 и 503 при ненастроенном токене.
- Sliding-window `MemoryRateLimiter` с `Retry-After` и отдельным лимитом на клиент.
- `/ready`, который возвращает 503 при недоступности модели; `/health` остаётся liveness.
- Версионируемый ответ цены квартиры с UTC-временем, `request_id` и `trace_id`.
- Streamlit frontend: форма квартиры, отдельный HTTP-клиент, проверка ответа, понятные ошибки, история сеанса и CSV.
- Backend- и frontend-тесты, отчёты и протоколы проверки.

## 2. Установка

Из корня проекта установи зависимости интерфейса:

```bash
python -m pip install -r frontend/requirements.txt
```

Backend dependencies по-прежнему устанавливаются через `requirements-dev.txt`.

## 3. Запуск backend (Git Bash)

В одном окне Git Bash:

```bash
export APP_DEMO_TOKEN="local-demo-token-change-me"
export APP_DEMO_CAN_PREDICT="true"
export RATE_LIMIT_REQUESTS="60"
export RATE_LIMIT_WINDOW_SECONDS="60"
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

Для PowerShell используй `$env:APP_DEMO_TOKEN="..."` и аналогично остальные переменные.

Перед запуском проверь `/health`, `/ready` и `/docs`. `/ready` должен вернуть 200 только при загруженной модели и препроцессоре. Если артефакты не найдены, `/ready` честно вернёт 503, а prediction endpoint может вернуть явно обозначенный fallback.

## 4. Запуск Streamlit frontend

Во втором окне Git Bash из корня проекта задай тот же токен:

```bash
export API_URL="http://127.0.0.1:8000"
export API_TOKEN="local-demo-token-change-me"
python -m streamlit run frontend/app.py
```

Для PowerShell:

```powershell
$env:API_URL="http://127.0.0.1:8000"
$env:API_TOKEN="local-demo-token-change-me"
python -m streamlit run frontend/app.py
```

Не публикуй реальное значение токена. Вариант Streamlit secrets показан в `frontend/.streamlit/secrets.toml.example`; сам `secrets.toml` не добавляй в Git.

## 5. Проверки

```bash
ruff check app tests frontend tests_frontend
python -m pytest tests/ -v
python -m pytest tests_frontend/ -v
```

В существующем GitHub Actions workflow добавлены шаги установки frontend-зависимостей и запуска frontend tests. Если автоматическое обновление workflow не удалось, добавь в job после backend pytest:

```yaml
      - name: Install frontend dependencies
        run: python -m pip install -r frontend/requirements.txt
      - name: Run frontend tests
        run: python -m pytest tests_frontend/ -v
```

## 6. Лимит и ограничения

Лимитер хранит историю в памяти одного процесса. Он сбрасывается при перезапуске и не объединяется между несколькими workers. Для лабораторной используй один worker; это не production DDoS protection. Учебный токен не имеет ротации и срока действия.

История Streamlit относится к текущему сеансу и ограничена последними 100 записями. В CSV не сохраняются токены и заголовки авторизации.

Модель обучена на синтетических данных. Предсказанные значения и fallback не являются реальными рыночными оценками.

## 7. Что нужно выполнить вручную перед сдачей

- Получить фактический зелёный статус backend и frontend тестов в GitHub Actions.
- Открыть Swagger и проверить реальный запрос с токеном.
- Запустить Streamlit и провести хотя бы один настоящий HTTP-запрос к backend с обученным артефактом.
- Проверить доступ, 429, fallback/ошибку соединения, историю и CSV.
- Заполнить `docs/lab7_test_results.md` и `docs/lab8_test_results.md`, приложить безопасные скриншоты.
](https://github.com/Lynglistick/home_sweet_home)
