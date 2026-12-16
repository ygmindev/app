from __future__ import annotations

from lib_shared.core.utils.base_model.base_model import BaseModel
from xgboost import XGBRegressor

from lib_ai.model.regression.base_regression.base_regression import EstimatorRegression


class XgboostRegressionParams(BaseModel):
    learning_rate: float = 0.1
    max_depth: int = 5
    n_estimators: int = 50
    subsample: float = 1


class XgboostRegression(EstimatorRegression[XgboostRegressionParams]):
    def _build_estimator(self, params: XgboostRegressionParams) -> XGBRegressor:
        return XGBRegressor(
            learning_rate=params.learning_rate,
            max_depth=params.max_depth,
            n_estimators=params.n_estimators,
            subsample=params.subsample,
        )
