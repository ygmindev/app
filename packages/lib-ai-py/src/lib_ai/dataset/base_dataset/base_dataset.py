from typing import Self, Sequence

import numpy as np
from lib_shared.core.utils.base_model.base_model import BaseModel

type BaseDatasetKeyModel = int | slice | Sequence[int] | np.ndarray


class BaseDataset(BaseModel):
    def head(
        self,
        n_rows: int = 1,
    ) -> Self:
        raise NotImplementedError("head() method not implemented")

    def split(
        self,
        size: float = 0.8,
        is_shuffle: bool = False,
        stratify: np.ndarray | None = None,
        random_seed: int | None = None,
    ) -> tuple[Self, Self]:
        raise NotImplementedError("split() method not implemented")
