import numpy as np

from lib_ai.data.matrix_data import MatrixData
from lib_ai.dataset.xy_dataset.xy_dataset import XYDataset
from lib_ai.model.regression.lightgbm_regression.lightgbm_regression import (
    LightgbmRegression,
    LightgbmRegressionParams,
)


def test_learns_linear_signal() -> None:
    rng = np.random.default_rng(0)
    x = rng.normal(size=(200, 3))
    y = 3.0 * x[:, 0] - 2.0 * x[:, 1] + rng.normal(scale=0.1, size=200)
    dataset = XYDataset(x=MatrixData(data=x), y=MatrixData(data=y.reshape(-1, 1)))

    model = LightgbmRegression(
        params=LightgbmRegressionParams(n_estimators=200, num_leaves=15, subsample=0.8),
    )
    model.fit(dataset=dataset)
    mse = model.evaluate(dataset=dataset).scores["mse"]

    assert mse < 0.5 * float(np.var(y))
