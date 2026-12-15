from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
MODEL_PATH = PROJECT_ROOT / "models" / "apartment_price_model.joblib"
PREPROCESSOR_PATH = PROJECT_ROOT / "artifacts" / "preprocessor.joblib"
MODEL_VERSION = "1.4.0"
CURRENCY = "RUB"
FALLBACK_PRICE_PER_SQM = 180_000.0
