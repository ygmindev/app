from typing import Iterator

import numpy as np
from lib_shared.core.errors.invalid_argument_error import InvalidArgumentError
from lib_shared.core.utils.base_model.base_model import BaseModel
from sklearn.model_selection import KFold, StratifiedKFold


class KfoldParams(BaseModel):
    n_rows: int | None = None
    n_splits: int = 5
    is_shuffle: bool = False
    random_state: int | None = None
    stratify: np.ndarray | None = None


def _kfold(
    params: KfoldParams,
) -> Iterator[tuple[np.ndarray, np.ndarray]]:
    if not params.n_rows:
        raise InvalidArgumentError("n_rows is required")
    x = np.arange(params.n_rows)
    if params.stratify is not None:
        fold = StratifiedKFold(
            n_splits=params.n_splits,
            shuffle=params.is_shuffle,
            random_state=params.random_state,
        )
        return fold.split(x, params.stratify)
    fold = KFold(
        n_splits=params.n_splits,
        shuffle=params.is_shuffle,
        random_state=params.random_state,
    )
    return fold.split(x)


kfold = _kfold
