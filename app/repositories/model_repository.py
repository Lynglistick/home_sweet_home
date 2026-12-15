import joblib

from app.core.config import MODEL_PATH, MODEL_VERSION, PREPROCESSOR_PATH


class ModelRepository:
    """Loads the model and its matching preprocessing artifact once at startup."""

    def load(self):
        missing = [path for path in (MODEL_PATH, PREPROCESSOR_PATH) if not path.exists()]
        if missing:
            paths = ", ".join(str(path) for path in missing)
            raise FileNotFoundError(f"Не найдены артефакты модели: {paths}")

        model_artifact = joblib.load(MODEL_PATH)
        preprocessor = joblib.load(PREPROCESSOR_PATH)
        model = model_artifact["model"]
        version = str(model_artifact.get("version", MODEL_VERSION))
        return model, preprocessor, version
