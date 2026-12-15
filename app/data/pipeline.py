"""Validate, clean, split and transform the apartment listings dataset."""

import json
import joblib
import mlflow
import pandas as pd
import yaml
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from app.core.config import PROJECT_ROOT
from app.data.contracts import RawApartmentSchema

RAW_PATH = PROJECT_ROOT / "data" / "raw" / "apartments.csv"
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
ARTIFACTS_DIR = PROJECT_ROOT / "artifacts"

NUMERIC_FEATURES = [
    "area_total", "rooms", "floor", "floors_total", "kitchen_area",
    "metro_minutes", "building_year",
]
CATEGORICAL_FEATURES = ["district"]
FEATURES = NUMERIC_FEATURES + CATEGORICAL_FEATURES
TARGET = "price"


def load_params() -> dict:
    with (PROJECT_ROOT / "params.yaml").open("r", encoding="utf-8") as file:
        return yaml.safe_load(file)


def run_pipeline() -> dict:
    if not RAW_PATH.exists():
        raise FileNotFoundError(
            f"Не найден {RAW_PATH}. Сначала выполните: python -m app.data.generate_dataset"
        )

    params = load_params()
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)

    raw = pd.read_csv(RAW_PATH, parse_dates=["listing_date"])
    validated = RawApartmentSchema.validate(raw)
    clean = validated.drop_duplicates(subset=["listing_id"]).copy()
    clean = clean.dropna(subset=[TARGET, "area_total"])
    clean = clean.sort_values("listing_date").reset_index(drop=True)

    if len(clean) < 30:
        raise ValueError("Для конвейера требуется не менее 30 корректных объявлений")

    train_share = float(params["data"]["train_share"])
    if not 0.5 <= train_share < 0.95:
        raise ValueError("data.train_share должен находиться в диапазоне [0.5, 0.95)")
    split_at = int(len(clean) * train_share)
    train_df = clean.iloc[:split_at].copy()
    test_df = clean.iloc[split_at:].copy()

    # Fit выполняется только на train: test не влияет на статистики imputation/scaling.
    preprocessor = ColumnTransformer(
        transformers=[
            (
                "numeric",
                Pipeline(
                    steps=[
                        ("imputer", SimpleImputer(strategy="median")),
                        ("scaler", StandardScaler()),
                    ]
                ),
                NUMERIC_FEATURES,
            ),
            (
                "categorical",
                Pipeline(
                    steps=[("imputer", SimpleImputer(strategy="most_frequent")),
                           ("onehot", OneHotEncoder(handle_unknown="ignore", sparse_output=False))]
                ),
                CATEGORICAL_FEATURES,
            ),
        ],
        remainder="drop",
    )

    x_train = preprocessor.fit_transform(train_df[FEATURES])
    x_test = preprocessor.transform(test_df[FEATURES])
    feature_names = preprocessor.get_feature_names_out().tolist()

    train_out = pd.DataFrame(x_train, columns=feature_names)
    test_out = pd.DataFrame(x_test, columns=feature_names)
    train_out[TARGET] = train_df[TARGET].to_numpy()
    test_out[TARGET] = test_df[TARGET].to_numpy()

    train_out.to_parquet(PROCESSED_DIR / "train.parquet", index=False)
    test_out.to_parquet(PROCESSED_DIR / "test.parquet", index=False)
    joblib.dump(preprocessor, ARTIFACTS_DIR / "preprocessor.joblib")

    report = {
        "raw_rows": int(len(raw)),
        "validated_rows": int(len(validated)),
        "clean_rows": int(len(clean)),
        "train_rows": int(len(train_out)),
        "test_rows": int(len(test_out)),
        "dropped_rows": int(len(raw) - len(clean)),
        "split_strategy": "time_ordered",
        "train_share": train_share,
        "feature_count_after_encoding": len(feature_names),
    }
    report_path = PROCESSED_DIR / "validation_report.json"
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    mlflow.set_tracking_uri((PROJECT_ROOT / "mlruns").as_uri())
    mlflow.set_experiment("apartment-price-data-pipeline")
    with mlflow.start_run(run_name="prepare-apartment-data"):
        mlflow.log_params({"split_strategy": "time_ordered", "train_share": train_share})
        mlflow.log_metrics({key: value for key, value in report.items() if isinstance(value, (int, float))})
        mlflow.log_artifact(str(report_path))
        mlflow.log_artifact(str(ARTIFACTS_DIR / "preprocessor.joblib"))

    print(json.dumps(report, ensure_ascii=False, indent=2))
    return report


if __name__ == "__main__":
    run_pipeline()
