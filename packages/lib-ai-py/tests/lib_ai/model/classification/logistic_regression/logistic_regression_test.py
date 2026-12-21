from lib_ai.model.classification.logistic_regression import (
    LogisticRegression,
    LogisticRegressionParams,
)


def test_logistic_regression_builds_from_params() -> None:
    model = LogisticRegression(params=LogisticRegressionParams(n_in=2, n_classes=3))

    assert model.params is not None
    assert model.params.n_in == 2
    assert model.params.n_classes == 3
    assert model._is_classification is True
