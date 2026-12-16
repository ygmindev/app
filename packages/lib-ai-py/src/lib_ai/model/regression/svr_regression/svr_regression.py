from __future__ import annotations

from lib_shared.core.utils.base_model.base_model import BaseModel
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVR

from lib_ai.model.regression.base_regression.base_regression import EstimatorRegression


class SvrRegressionParams(BaseModel):
    kernel: str = "rbf"
    c: float = 1.0
    epsilon: float = 0.1
    gamma: str | float = "scale"


class SvrRegression(EstimatorRegression[SvrRegressionParams]):
    def _build_estimator(self, params: SvrRegressionParams) -> Pipeline:
        return Pipeline(
            [
                ("scaler", StandardScaler()),
                (
                    "model",
                    SVR(
                        kernel=params.kernel,
                        C=params.c,
                        epsilon=params.epsilon,
                        gamma=params.gamma,
                    ),
                ),
            ]
        )
