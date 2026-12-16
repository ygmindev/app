from __future__ import annotations

from lib_shared.core.utils.base_model.base_model import BaseModel
from sklearn.linear_model import Ridge
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from lib_ai.model.regression.base_regression.base_regression import EstimatorRegression


class RidgeRegressionParams(BaseModel):
    alpha: float = 1.0


class RidgeRegression(EstimatorRegression[RidgeRegressionParams]):
    def _build_estimator(self, params: RidgeRegressionParams) -> Pipeline:
        return Pipeline(
            [
                ("scaler", StandardScaler()),
                ("model", Ridge(alpha=params.alpha)),
            ]
        )
