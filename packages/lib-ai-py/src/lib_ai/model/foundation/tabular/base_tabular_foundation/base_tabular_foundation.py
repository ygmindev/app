from __future__ import annotations

from abc import abstractmethod
from typing import Any

import numpy as np
from lib_shared.core.utils.base_model.base_model import BaseModel
from lib_shared.core.utils.not_found_exception import NotFoundException
from lib_shared.core.utils.private_field.private_field import PrivateField

from lib_ai.data.matrix_data import MatrixData
from lib_ai.dataset.xy_dataset.xy_dataset import XYDataset
from lib_ai.model.regression.base_regression.base_regression import BaseRegression


class BaseTabularFoundationParams(BaseModel):
    device: str | None = None
    random_state: int = 0


class BaseTabularFoundation[TParams: BaseTabularFoundationParams](
    BaseRegression[
        TParams,
        None,
        None,
        None,
        MatrixData,
        MatrixData,
    ]
):
    _x_train: np.ndarray | None = PrivateField(default=None)
    _y_train: np.ndarray | None = PrivateField(default=None)

    def fit(
        self,
        dataset: XYDataset[MatrixData, MatrixData],
        params: None = None,
    ) -> None:
        if dataset.y is None:
            raise NotFoundException("y")
        self._x_train = dataset.x.to_numpy()
        self._y_train = dataset.y.to_numpy().reshape(-1)

    def predict(
        self,
        data: MatrixData,
        params: None = None,
    ) -> MatrixData:
        if self._x_train is None or self._y_train is None:
            raise NotFoundException("training data; call fit first")
        y_pred = self._predict(
            self._x_train,
            self._y_train,
            data.to_numpy(),
        )
        return MatrixData(data=np.asarray(y_pred, dtype=np.float64).reshape(-1))

    @abstractmethod
    def _predict(
        self,
        x_train: np.ndarray,
        y_train: np.ndarray,
        x_test: np.ndarray,
    ) -> Any: ...
