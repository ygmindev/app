from __future__ import annotations

from lib_shared.core.utils.base_model.base_model import BaseModel
from sklearn.ensemble import ExtraTreesRegressor

from lib_ai.model.regression.base_regression.base_regression import EstimatorRegression


class ExtraTreesRegressionParams(BaseModel):
    n_estimators: int = 100
    max_depth: int | None = None
    min_samples_leaf: int = 1
    max_features: float | str = 1.0
    random_state: int = 0


class ExtraTreesRegression(EstimatorRegression[ExtraTreesRegressionParams]):
    def _build_estimator(
        self, params: ExtraTreesRegressionParams
    ) -> ExtraTreesRegressor:
        return ExtraTreesRegressor(
            n_estimators=params.n_estimators,
            max_depth=params.max_depth,
            min_samples_leaf=params.min_samples_leaf,
            max_features=params.max_features,
            random_state=params.random_state,
            n_jobs=-1,
        )
