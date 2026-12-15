"""Streamlit user interface for apartment-price estimates."""

from __future__ import annotations

import os
from datetime import datetime, timezone

import pandas as pd
import streamlit as st

from frontend.api_client import ApiClientError, request_prediction


st.set_page_config(page_title="Оценка стоимости квартиры", page_icon="🏠", layout="centered")
st.title("Предсказание стоимости квартиры")
st.caption(
    "Учебная система. Модель обучена на синтетических данных; "
    "результат не является рыночной оценкой или финансовой рекомендацией."
)


def read_setting(name: str, default: str = "") -> str:
    value = os.getenv(name)
    if value:
        return value
    try:
        return str(st.secrets.get(name, default))
    except Exception:
        return default


api_url = read_setting("API_URL", "http://127.0.0.1:8000")
api_token = read_setting("API_TOKEN")
st.session_state.setdefault("history", [])
st.session_state.setdefault("latest_result", None)

DISTRICTS = {
    "Центральный": "central",
    "Северный": "north",
    "Южный": "south",
    "Западный": "west",
    "Восточный": "east",
}

st.subheader("Характеристики квартиры")

floor_col1, floor_col2 = st.columns(2)

with floor_col1:
    floors_total = st.number_input(
        "Этажность дома",
        min_value=1,
        max_value=100,
        value=12,
        step=1,
        key="floors_total",
    )

with floor_col2:
    floor = st.number_input(
        "Этаж квартиры",
        min_value=1,
        max_value=int(floors_total),
        value=min(5, int(floors_total)),
        step=1,
        key="floor",
    )

with st.form("apartment-prediction-form"):
    col1, col2 = st.columns(2)

    with col1:
        area_total = st.number_input(
            "Общая площадь, м²",
            min_value=10.1,
            max_value=500.0,
            value=56.5,
            step=0.5,
        )
        rooms = st.number_input(
            "Количество комнат",
            min_value=1,
            max_value=10,
            value=2,
            step=1,
        )

    with col2:
        kitchen_max = min(100.0, max(0.1, area_total - 0.1))
        kitchen_default = min(9.2, kitchen_max)

        kitchen_area = st.number_input(
            "Площадь кухни, м²",
            min_value=0.1,
            max_value=kitchen_max,
            value=kitchen_default,
            step=0.1,
        )
        metro_minutes = st.number_input(
            "Время до метро, мин",
            min_value=0,
            max_value=180,
            value=8,
            step=1,
        )
        building_year = st.number_input(
            "Год постройки",
            min_value=1800,
            max_value=2100,
            value=2008,
            step=1,
        )
        district_label = st.selectbox("Район", list(DISTRICTS))

    submitted = st.form_submit_button(
        "Рассчитать стоимость",
        type="primary",
    )
if submitted:
    # Clear the previous card first: a failed new request must not look like an old success.
    st.session_state["latest_result"] = None
    payload = {
        "area_total": float(area_total),
        "rooms": int(rooms),
        "floor": int(floor),
        "floors_total": int(floors_total),
        "kitchen_area": float(kitchen_area),
        "metro_minutes": int(metro_minutes),
        "building_year": int(building_year),
        "district": DISTRICTS[district_label],
    }
    history_row = {
        "requested_at_utc": datetime.now(timezone.utc).isoformat(),
        **payload,
    }
    try:
        with st.spinner("Запрашиваем прогноз у API..."):
            result = request_prediction(api_url, api_token, payload)
    except ApiClientError as exc:
        history_row.update(status="error", error_code=exc.code)
        st.error(exc.message)
        st.warning("Для этого обращения оценка не сформирована.")
        if exc.retry_after:
            st.info(f"Сервер рекомендует повторить запрос через: {exc.retry_after}")
    else:
        st.session_state["latest_result"] = result.model_dump(mode="json")
        history_row.update(
            status="degraded" if result.source == "fallback_rule" else "success",
            predicted_price=result.predicted_price,
            currency=result.currency,
            source=result.source,
            model_version=result.model_version,
            request_id=result.request_id,
            trace_id=result.trace_id,
            latency_ms=result.latency_ms,
            manual_review_required=result.manual_review_required,
        )
    st.session_state["history"].append(history_row)
    st.session_state["history"] = st.session_state["history"][-100:]

latest = st.session_state.get("latest_result")
if latest:
    st.divider()
    st.subheader("Результат")
    if latest["source"] == "fallback_rule":
        st.warning(
            "Резервный режим: модель недоступна. Значение рассчитано по учебному правилу "
            "и требует ручной проверки. Это не рыночная оценка."
        )
    else:
        st.info("Оценка получена от ML-модели. Модель обучена на синтетических данных.")

    st.metric("Предсказанная стоимость", f"{latest['predicted_price']:,.0f} ₽")
    st.write("Источник:", latest["source"])
    st.write("Версия модели:", latest["model_version"])
    st.write("Требуется ручная проверка:", "Да" if latest["manual_review_required"] else "Нет")
    st.write("ID обращения:", latest["request_id"])
    st.write("Длительность инференса, мс:", latest["latency_ms"])
    st.write("Время ответа (UTC):", latest["timestamp_utc"])
    if latest["manual_review_required"]:
        st.warning("Для этой оценки предусмотрена дополнительная ручная проверка.")

st.divider()
st.subheader("История текущего сеанса")
if st.button("Очистить историю"):
    st.session_state["history"] = []

history = st.session_state["history"]
if history:
    history_frame = pd.DataFrame(history)
    st.dataframe(history_frame, use_container_width=True, hide_index=True)
    csv_bytes = history_frame.to_csv(index=False).encode("utf-8-sig")
    st.download_button(
        "Скачать историю в CSV",
        data=csv_bytes,
        file_name="apartment_prediction_history.csv",
        mime="text/csv",
    )
else:
    st.caption("В этом сеансе ещё нет обращений.")

st.caption(
    "История хранится только в состоянии текущего сеанса Streamlit (последние 100 обращений). "
    "Токен доступа не включается в историю и CSV."
)
