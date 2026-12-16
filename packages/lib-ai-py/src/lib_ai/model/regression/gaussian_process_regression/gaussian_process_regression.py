from __future__ import annotations

from lib_shared.core.utils.base_model.base_model import BaseModel
from sklearn.gaussian_process import GaussianProcessRegressor
from sklearn.gaussian_process.kernels import RBF, ConstantKernel, Matern, WhiteKernel
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from lib_ai.model.regression.base_regression.base_regression import EstimatorRegression


class GaussianProcessRegressionParams(BaseModel):
    kernel: str = "rbf"
    length_scale: float = 1.0
    noise_level: float = 1.0
    alpha: float = 1e-6
    n_restarts_optimizer: int = 0
    normalize_y: bool = True
    random_state: int = 0


class GaussianProcessRegression(EstimatorRegression[GaussianProcessRegressionParams]):
    def _build_estimator(self, params: GaussianProcessRegressionParams) -> Pipeline:
        base_kernel = (
            Matern(length_scale=params.length_scale, nu=1.5)
            if params.kernel == "matern"
            else RBF(length_scale=params.length_scale)
        )
        kernel = ConstantKernel(1.0) * base_kernel + WhiteKernel(
            noise_level=params.noise_level
        )
        return Pipeline(
            [
                ("scaler", StandardScaler()),
                (
                    "model",
                    GaussianProcessRegressor(
                        kernel=kernel,
                        alpha=params.alpha,
                        n_restarts_optimizer=params.n_restarts_optimizer,
                        normalize_y=params.normalize_y,
                        random_state=params.random_state,
                    ),
                ),
            ]
        )
