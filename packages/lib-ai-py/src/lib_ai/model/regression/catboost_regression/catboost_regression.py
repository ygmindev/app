from __future__ import annotations

from catboost import CatBoostRegressor
from lib_shared.core.utils.base_model.base_model import BaseModel

from lib_ai.model.regression.base_regression.base_regression import EstimatorRegression


class CatboostRegressionParams(BaseModel):
    learning_rate: float = 0.1
    depth: int = 6
    iterations: int = 100
    l2_leaf_reg: float = 3.0
    random_seed: int = 0


class CatboostRegression(EstimatorRegression[CatboostRegressionParams]):
    def _build_estimator(self, params: CatboostRegressionParams) -> CatBoostRegressor:
        return CatBoostRegressor(
            learning_rate=params.learning_rate,
            depth=params.depth,
            iterations=params.iterations,
            l2_leaf_reg=params.l2_leaf_reg,
            random_seed=params.random_seed,
            verbose=False,
            allow_writing_files=False,
        )
