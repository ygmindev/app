from __future__ import annotations

from lib_shared.core.utils.base_model.base_model import BaseModel
from sklearn.neural_network import MLPRegressor
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from lib_ai.model.regression.base_regression.base_regression import EstimatorRegression


class MlpRegressionParams(BaseModel):
    hidden_layer_sizes: tuple[int, ...] = (64, 32)
    alpha: float = 1e-4
    learning_rate_init: float = 1e-3
    max_iter: int = 1000
    random_state: int = 0


class MlpRegression(EstimatorRegression[MlpRegressionParams]):
    def _build_estimator(self, params: MlpRegressionParams) -> Pipeline:
        return Pipeline(
            [
                ("scaler", StandardScaler()),
                (
                    "model",
                    MLPRegressor(
                        hidden_layer_sizes=params.hidden_layer_sizes,
                        alpha=params.alpha,
                        learning_rate_init=params.learning_rate_init,
                        max_iter=params.max_iter,
                        random_state=params.random_state,
                    ),
                ),
            ]
        )
