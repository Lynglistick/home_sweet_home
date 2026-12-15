import pandas as pd


class ModelInference:
    def __init__(self, model, preprocessor):
        self.model = model
        self.preprocessor = preprocessor

    def predict_price(self, features: dict) -> float:
        if self.model is None or self.preprocessor is None:
            raise RuntimeError("Артефакты модели не загружены")
        frame = pd.DataFrame([features])
        transformed = self.preprocessor.transform(frame)
        # Preserve feature names/order used during regressor training.
        transformed_frame = pd.DataFrame(
            transformed, columns=self.preprocessor.get_feature_names_out()
        )
        prediction = float(self.model.predict(transformed_frame)[0])
        if not pd.notna(prediction) or prediction <= 0:
            raise RuntimeError("Модель вернула некорректную цену")
        return prediction
