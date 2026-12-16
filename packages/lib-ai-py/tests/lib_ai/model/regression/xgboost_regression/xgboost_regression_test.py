import numpy as np

from lib_ai.data.matrix_data import MatrixData
from lib_ai.dataset.xy_dataset.xy_dataset import XYDataset
from lib_ai.model.regression.xgboost_regression import (
    XgboostRegression,
    XgboostRegressionParams,
)


def test_learns_linear_signal() -> None:
    rng = np.random.default_rng(0)
    x = rng.normal(size=(200, 3))
    y = 3.0 * x[:, 0] - 2.0 * x[:, 1] + rng.normal(scale=0.1, size=200)
    dataset = XYDataset(x=MatrixData(data=x), y=MatrixData(data=y.reshape(-1, 1)))

    model = XgboostRegression(params=XgboostRegressionParams(n_estimators=100))
    model.fit(dataset=dataset)
    assert model.evaluate(dataset=dataset).scores["mse"] < 0.5 * float(np.var(y))
