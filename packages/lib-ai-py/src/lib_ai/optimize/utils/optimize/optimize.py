from __future__ import annotations

from typing import Any, Callable, Mapping, Tuple, cast

import numpy as np
from hyperopt import STATUS_OK, Trials, fmin, hp, space_eval, tpe
from lib_shared.core.utils.base_model.base_model import BaseModel
from lib_shared.core.utils.invalid_type_exception import InvalidTypeException

from lib_ai.model.utils.early_stopping import EarlyStopping
from lib_ai.optimize.utils.optimize.constants import OptimizeSpaceDistribution
from lib_ai.scoring.constants import ScoringMode


class OptimizeSpaceMinMaxParams(BaseModel):
    lower: float
    upper: float


class OptimizeSpaceQMinMaxParams(OptimizeSpaceMinMaxParams):
    q: int = 1


class OptimizeSpaceNormalParams(BaseModel):
    mu: float
    sigma: float


class OptimizeSpaceQNormalParams(OptimizeSpaceNormalParams):
    q: float = 1.0


class OptimizeSpaceOptionsParams(BaseModel):
    options: list[Any]


type OptimizeSpaceParams = (
    OptimizeSpaceMinMaxParams
    | OptimizeSpaceQMinMaxParams
    | OptimizeSpaceNormalParams
    | OptimizeSpaceQNormalParams
    | OptimizeSpaceOptionsParams
)

type OptimizeSpaceModel = dict[
    str,
    tuple[OptimizeSpaceDistribution, OptimizeSpaceParams],
]


class OptimizeParams(BaseModel):
    n_trials: int
    spaces: list[OptimizeSpaceModel]
    objective: Callable[[Any], float] | None = None
    scoring_mode: ScoringMode = ScoringMode.MIN
    random_seed: int | None = None


def _get_space(
    name: str,
    dist: OptimizeSpaceDistribution | str,
    params: OptimizeSpaceParams,
) -> Any:
    match OptimizeSpaceDistribution(dist):
        case OptimizeSpaceDistribution.LOG_NORMAL:
            p = cast(OptimizeSpaceNormalParams, params)
            return hp.lognormal(name, p.mu, p.sigma)
        case OptimizeSpaceDistribution.OPTIONS:
            p = cast(OptimizeSpaceOptionsParams, params)
            return hp.choice(name, p.options)
        case OptimizeSpaceDistribution.Q_LOG_NORMAL:
            p = cast(OptimizeSpaceQNormalParams, params)
            return hp.qlognormal(name, p.mu, p.sigma, p.q)
        case OptimizeSpaceDistribution.Q_UNIFORM:
            p = cast(OptimizeSpaceQMinMaxParams, params)
            if p.q == 1:
                return hp.uniformint(name, p.lower, p.upper)
            return hp.quniform(name, p.lower, p.upper, p.q)
        case OptimizeSpaceDistribution.UNIFORM:
            p = cast(OptimizeSpaceMinMaxParams, params)
            return hp.uniform(name, p.lower, p.upper)
        case _:
            raise InvalidTypeException()


def _optimize[TType: Mapping[str, Any]](
    params: OptimizeParams,
) -> TType:
    if params.objective is None:
        raise ValueError("OptimizeParams.objective is required")
    objective = params.objective

    scoring_mode = ScoringMode(params.scoring_mode)

    def _objective(space: TType) -> dict[str, Any]:
        score = objective(space)
        loss = score if scoring_mode is ScoringMode.MIN else -score
        return {"loss": loss, "status": STATUS_OK}

    space = hp.choice(
        "optimize",
        [{k: _get_space(k, *v) for k, v in s.items()} for s in params.spaces],
    )

    early_stopping = EarlyStopping()

    def _early_stopping(trials, *args) -> tuple[bool, Tuple[Any, ...]]:
        losses = trials.losses()
        if not losses or losses[-1] is None:
            return False, args
        return early_stopping.stop(score=losses[-1]), args

    trials = Trials()
    fmin_kwargs: dict[str, Any] = {
        "algo": tpe.suggest,
        "early_stop_fn": _early_stopping,
        "fn": _objective,
        "max_evals": params.n_trials,
        "space": space,
        "trials": trials,
        "verbose": False,
    }
    if params.random_seed is not None:
        fmin_kwargs["rstate"] = np.random.default_rng(params.random_seed)

    best = fmin(**fmin_kwargs)
    decoded = space_eval(space, best) if best else {}
    return cast(TType, decoded)


optimize = _optimize
