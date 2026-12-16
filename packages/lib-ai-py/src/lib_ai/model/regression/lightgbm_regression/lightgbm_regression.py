from __future__ import annotations

from lib_shared.core.utils.base_model.base_model import BaseModel
from lightgbm import LGBMRegressor

from lib_ai.model.regression.base_regression.base_regression import EstimatorRegression


class LightgbmRegressionParams(BaseModel):
    learning_rate: float = 0.1
    max_depth: int = -1
    n_estimators: int = 100
    num_leaves: int = 31
    subsample: float = 1.0
    random_state: int = 0


class LightgbmRegression(EstimatorRegression[LightgbmRegressionParams]):
    def _build_estimator(self, params: LightgbmRegressionParams) -> LGBMRegressor:
        return LGBMRegressor(
            learning_rate=params.learning_rate,
            max_depth=params.max_depth,
            n_estimators=params.n_estimators,
            num_leaves=params.num_leaves,
            subsample=params.subsample,
            subsample_freq=1 if params.subsample < 1.0 else 0,
            random_state=params.random_state,
            verbose=-1,
        )
