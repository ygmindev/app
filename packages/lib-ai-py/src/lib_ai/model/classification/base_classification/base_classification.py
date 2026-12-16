from __future__ import annotations

from lib_shared.core.utils.base_model.base_model import BaseModel

from lib_ai.data.base_data import BaseData
from lib_ai.data.matrix_data import MatrixData
from lib_ai.model.trainable.trainable import Trainable
from lib_ai.scoring.scorer.accuracy_scorer.accuracy_scorer import accuracy_scorer
from lib_ai.scoring.scorer.cross_entropy_scorer.cross_entropy_scorer import (
    cross_entropy_scorer,
)
from lib_ai.scoring.scorer.f1_scorer.f1_scorer import f1_scorer
from lib_ai.scoring.scorer.recall_scorer.recall_scorer import recall_scorer
from lib_ai.scoring.utils.scorable.scorable import DecoratedScorer


class BaseClassification[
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
    objective: DecoratedScorer | None = cross_entropy_scorer
    scorer: DecoratedScorer | list[DecoratedScorer] = [
        f1_scorer,
        accuracy_scorer,
        recall_scorer,
    ]

    def predict_probability(
        self,
        data: TX,
        params: TPred | None = None,
    ) -> MatrixData: ...
