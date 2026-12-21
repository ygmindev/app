import numpy as np
import pytest
from lib_shared.core.utils.not_found_exception import NotFoundException

from lib_ai.data.matrix_data import MatrixData
from lib_ai.dataset.xy_dataset.xy_dataset import XYDataset
from lib_ai.model.foundation.tabular.base_tabular_foundation import (
    BaseTabularFoundation,
    BaseTabularFoundationParams,
)


class _TrainMeanPredictor(BaseTabularFoundation[BaseTabularFoundationParams]):
    """Stand-in for a pretrained in-context learner: predicts the training mean."""

    def _predict(
        self,
        x_train: np.ndarray,
        y_train: np.ndarray,
        x_test: np.ndarray,
    ) -> np.ndarray:
        return np.full(len(x_test), y_train.mean())


def _dataset(n_rows: int) -> XYDataset[MatrixData, MatrixData]:
    rng = np.random.default_rng(0)
    x = rng.normal(size=(n_rows, 3))
    y = x[:, :1] * 2.0 + 1.0
    return XYDataset(x=MatrixData(data=x), y=MatrixData(data=y))


def test_fit_then_predict_uses_training_context() -> None:
    dataset = _dataset(20)
    model = _TrainMeanPredictor(params=BaseTabularFoundationParams())

    model.fit(dataset=dataset)
    prediction = model.predict(dataset.x)

    assert dataset.y is not None
    expected_mean = dataset.y.to_numpy().reshape(-1).mean()
    assert prediction.to_numpy().reshape(-1) == pytest.approx(np.full(20, expected_mean))


def test_predict_before_fit_raises() -> None:
    model = _TrainMeanPredictor(params=BaseTabularFoundationParams())

    with pytest.raises(NotFoundException):
        model.predict(_dataset(5).x)


def test_cv_runs_through_foundation_model() -> None:
    from lib_ai.core.utils.kfold.kfold import KfoldParams

    model = _TrainMeanPredictor(params=BaseTabularFoundationParams())

    result = model.cv(
        dataset=_dataset(30),
        kfold_params=KfoldParams(n_splits=3, is_shuffle=True, random_state=0),
    )

    assert len(result.scores) == 3
    assert result.average >= 0.0
