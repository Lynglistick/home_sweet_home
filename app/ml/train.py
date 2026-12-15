"""Train the regressor on the prepared feature matrices."""

import json
from pathlib import Path

import joblib
import mlflow
import pandas as pd
import yaml
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

from app.core.config import MODEL_PATH, MODEL_VERSION, PROJECT_ROOT

TRAIN_PATH = PROJECT_ROOT / "data" / "processed" / "train.parquet"
TEST_PATH = PROJECT_ROOT / "data" / "processed" / "test.parquet"
PREPROCESSOR_PATH = PROJECT_ROOT / "artifacts" / "preprocessor.joblib"
TARGET = "price"


def train_model(output_path: Path = MODEL_PATH) -> dict:
    for required in (TRAIN_PATH, TEST_PATH, PREPROCESSOR_PATH):
        if not required.exists():
            raise FileNotFoundError(
                f"Не найден артефакт {required}. Сначала выполните: dvc repro"
            )

    with (PROJECT_ROOT / "params.yaml").open("r", encoding="utf-8") as file:
        params = yaml.safe_load(file)["model"]

    train_df = pd.read_parquet(TRAIN_PATH)
    test_df = pd.read_parquet(TEST_PATH)
    x_train, y_train = train_df.drop(columns=[TARGET]), train_df[TARGET]
    x_test, y_test = test_df.drop(columns=[TARGET]), test_df[TARGET]

    model = RandomForestRegressor(
        n_estimators=int(params["n_estimators"]),
        min_samples_leaf=int(params["min_samples_leaf"]),
        random_state=int(params["random_state"]),
        n_jobs=-1,
    )
    model.fit(x_train, y_train)
    predictions = model.predict(x_test)

    metrics = {
        "mae": float(mean_absolute_error(y_test, predictions)),
        "rmse": float(mean_squared_error(y_test, predictions) ** 0.5),
        "r2": float(r2_score(y_test, predictions)),
        "model_version": MODEL_VERSION,
        "dataset": "synthetic-apartment-listings",
        "train_rows": int(len(train_df)),
        "test_rows": int(len(test_df)),
        "warning": "Метрики на синтетических данных не отражают качество на реальном рынке.",
    }

    output_path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump({"model": model, "version": MODEL_VERSION}, output_path)
    metrics_path = PROJECT_ROOT / "data" / "processed" / "training_metrics.json"
    metrics_path.write_text(
    json.dumps(metrics, ensure_ascii=True, indent=2),
    encoding="utf-8",
)

    mlflow.set_tracking_uri((PROJECT_ROOT / "mlruns").as_uri())
    mlflow.set_experiment("apartment-price-model-training")
    with mlflow.start_run(run_name=f"random-forest-{MODEL_VERSION}"):
        mlflow.log_params(params)
        mlflow.log_metrics({"mae": metrics["mae"], "rmse": metrics["rmse"], "r2": metrics["r2"]})
        mlflow.log_param("model_version", MODEL_VERSION)
        mlflow.log_param("dataset", metrics["dataset"])
        mlflow.log_artifact(str(metrics_path))
        mlflow.log_artifact(str(output_path))
        mlflow.log_artifact(str(PREPROCESSOR_PATH))

    print(json.dumps(metrics, ensure_ascii=False, indent=2))
    print(f"Модель сохранена: {output_path}")
    return metrics


if __name__ == "__main__":
    train_model()
