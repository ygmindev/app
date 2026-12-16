from __future__ import annotations

from abc import abstractmethod
from typing import Any

from lib_shared.core.errors.invalid_argument_error.invalid_argument_error import (
    InvalidArgumentError,
)
from lib_shared.core.utils.base_model.base_model import BaseModel
from lib_shared.core.utils.not_found_exception import NotFoundException
from lib_shared.core.utils.private_field.private_field import PrivateField

from lib_ai.data.base_data import BaseData
from lib_ai.data.matrix_data import MatrixData
from lib_ai.dataset.xy_dataset.xy_dataset import XYDataset
from lib_ai.model.trainable.trainable import Trainable
from lib_ai.scoring.scorer.mse_scorer.mse_scorer import mse_scorer
from lib_ai.scoring.utils.scorable.scorable import DecoratedScorer


class BaseRegression[
    TParams: BaseModel,
    TFit,
    TEval,
    TPred,
    TX: BaseData,
    TY: BaseData | None,
](
    Trainable[
        TParams,
        TFit,
        TEval,
        TPred,
        TX,
        TY,
    ],
):
    scorer: DecoratedScorer | list[DecoratedScorer] = [mse_scorer]


class EstimatorRegression[TParams: BaseModel](
    BaseRegression[
        TParams,
        None,
        None,
        None,
        MatrixData,
        MatrixData,
    ]
):
    _instance: Any = PrivateField()

    @abstractmethod
    def _build_estimator(self, params: TParams) -> Any: ...

    def model_post_init(self, __context: Any) -> None:
        if not self.params:
            raise InvalidArgumentError("params")
        self._instance = self._build_estimator(self.params)

    def predict(
        self,
        data: MatrixData,
        params: None = None,
    ) -> MatrixData:
        return MatrixData(data=self._instance.predict(data.to_numpy()))

    def fit(
        self,
        dataset: XYDataset[MatrixData, MatrixData],
        params: None = None,
    ) -> None:
        if dataset.y is None:
            raise NotFoundException("y")
        self._instance.fit(dataset.x.to_numpy(), dataset.y.to_numpy().reshape(-1))
