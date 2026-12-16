from __future__ import annotations

from lib_shared.core.utils.base_model.base_model import BaseModel
from sklearn.linear_model import ElasticNet
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from lib_ai.model.regression.base_regression.base_regression import EstimatorRegression


class ElasticNetRegressionParams(BaseModel):
    alpha: float = 1.0
    l1_ratio: float = 0.5
    max_iter: int = 2000
    random_state: int = 0


class ElasticNetRegression(EstimatorRegression[ElasticNetRegressionParams]):
    def _build_estimator(self, params: ElasticNetRegressionParams) -> Pipeline:
        return Pipeline(
            [
                ("scaler", StandardScaler()),
                (
                    "model",
                    ElasticNet(
                        alpha=params.alpha,
                        l1_ratio=params.l1_ratio,
                        max_iter=params.max_iter,
                        random_state=params.random_state,
                    ),
                ),
            ]
        )
