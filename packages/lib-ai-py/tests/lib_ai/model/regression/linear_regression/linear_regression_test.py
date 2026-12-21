from lib_ai.model.regression.linear_regression import (
    LinearRegression,
    LinearRegressionParams,
)


def test_linear_regression_builds_from_params() -> None:
    model = LinearRegression(params=LinearRegressionParams(n_in=2))

    assert model.params is not None
    assert model.params.n_in == 2
    assert model._is_classification is False


def test_linear_regression_rebuilds_from_its_own_params() -> None:
    # Trainable.cv and optimize rebuild instances via cls(params=...); this must not fail.
    params = LinearRegressionParams(n_in=3)
    rebuilt = LinearRegression(params=params)

    assert rebuilt.params == params
