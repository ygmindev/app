from __future__ import annotations

from typing import Any, Mapping

import numpy as np
from lib_shared.core.utils.base_model.base_model import BaseModel
from lib_shared.core.utils.logger.logger import logger
from lib_shared.core.utils.not_found_exception import NotFoundException

from lib_ai.core.utils.kfold import kfold
from lib_ai.core.utils.kfold.kfold import KfoldParams
from lib_ai.data.base_data import BaseData
from lib_ai.data.matrix_data import MatrixData
from lib_ai.dataset.xy_dataset.xy_dataset import XYDataset
from lib_ai.optimize.utils.optimize.optimize import OptimizeParams, optimize
from lib_ai.scoring.constants import ScoringMode
from lib_ai.scoring.scorer.mse_scorer.mse_scorer import mse_scorer
from lib_ai.scoring.utils.scorable.scorable import DecoratedScorer


class CvResult(BaseModel):
    average: float
    scores: list[float]


class EvaluationResult(BaseModel):
    scores: Mapping[str, float]


class OptimizeResult[TParams: BaseModel](BaseModel):
    best_params: TParams
    best_score: float


class Trainable[
    TParams: BaseModel,
    TFit,
    TEval,
    TPred,
    TX: BaseData,
    TY: BaseData | None,
](BaseModel):
    # Default matches BaseRegression; subclasses override it (e.g. BaseClassification).
    scorer: DecoratedScorer | list[DecoratedScorer] = mse_scorer
    params: TParams | None = None
    objective: DecoratedScorer | None = None

    def cv(
        self,
        dataset: XYDataset[TX, TY],
        kfold_params: KfoldParams,
        instance_params: TParams | None = None,
        eval_params: TEval | None = None,
        fit_params: TFit | None = None,
    ) -> CvResult:
        cls = type(self)
        scorer_primary = self.scorer[0] if isinstance(self.scorer, list) else self.scorer

        scores = []
        fold_params = kfold_params.clone(n_rows=len(dataset))
        for train, test in kfold(fold_params):
            params = instance_params if instance_params is not None else self.params
            instance = cls(params=params)
            trainset, testset = dataset[train], dataset[test]
            instance.fit(
                dataset=trainset,
                params=fit_params,
            )
            score = instance.evaluate(testset, params=eval_params).scores[scorer_primary.name]
            scores.append(score)

        result = CvResult(
            average=float(np.average(scores)),
            scores=scores,
        )
        logger.info(result)
        return result

    def optimize(
        self,
        dataset: XYDataset[TX, TY],
        optimize_params: OptimizeParams,
        kfold_params: KfoldParams,
        instance_params: TParams | None = None,
        eval_params: TEval | None = None,
        fit_params: TFit | None = None,
    ) -> OptimizeResult[TParams]:
        base_params = instance_params if instance_params is not None else self.params
        if base_params is None:
            raise NotFoundException("params")

        params_cls = type(base_params)
        base_dict = base_params.model_dump()
        scorer_primary = self.scorer[0] if isinstance(self.scorer, list) else self.scorer
        scoring_mode = ScoringMode.MIN if scorer_primary.is_loss else ScoringMode.MAX

        best_score = float("inf") if scoring_mode is ScoringMode.MIN else float("-inf")

        def _objective(candidate: Mapping[str, Any]) -> float:
            nonlocal best_score
            merged = params_cls.model_validate({**base_dict, **candidate})
            cv_result = self.cv(
                dataset=dataset,
                kfold_params=kfold_params,
                instance_params=merged,
                eval_params=eval_params,
                fit_params=fit_params,
            )
            score = cv_result.average
            if (scoring_mode is ScoringMode.MIN and score < best_score) or (
                scoring_mode is ScoringMode.MAX and score > best_score
            ):
                best_score = score
            return score

        run_params = optimize_params.model_copy(
            update={
                "objective": _objective,
                "scoring_mode": scoring_mode,
            }
        )
        best_dict = optimize(run_params)
        best_params = params_cls.model_validate({**base_dict, **best_dict})
        self.params = best_params
        self.model_post_init(None)

        return OptimizeResult(best_params=best_params, best_score=best_score)

    def predict(
        self,
        data: TX,
        params: TPred | None = None,
    ) -> MatrixData:
        raise NotImplementedError("predict() method not implemented")

    def evaluate(
        self,
        dataset: XYDataset[TX, TY],
        params: TEval | None = None,
    ) -> EvaluationResult:
        scorers = self.scorer if isinstance(self.scorer, list) else [self.scorer]
        y = dataset.y
        if y is None:
            raise NotFoundException("y")
        y_pred = self.predict(dataset.x)
        if y_pred is None:
            raise NotFoundException("y_pred")
        result = EvaluationResult(scores={scorer.name: scorer(y_pred, y) for scorer in scorers})
        logger.debug(result)
        return result

    def fit(
        self,
        dataset: XYDataset[TX, TY],
        params: TFit | None = None,
    ) -> None: ...
