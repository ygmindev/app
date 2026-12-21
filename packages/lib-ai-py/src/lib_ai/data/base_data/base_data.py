from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Sized
from typing import Any, Self, cast

import numpy as np
import torch
from lib_shared.core.constants import DataType
from lib_shared.core.utils.base_model.base_model import BaseModel

from lib_ai.core.utils.split_indices.split_indices import split_indices


class BaseData[TType: Sized](BaseModel, ABC):
    data: TType

    def _wrap(self, data: TType) -> Self:
        return self.model_copy(update={"data": data})

    def __len__(self) -> int:
        return len(self.data)

    @property
    def is_empty(self) -> bool:
        return len(self) == 0

    def __eq__(self, other: object) -> bool:
        if type(self) is not type(other):
            return NotImplemented
        return self.equals(cast(Self, other))

    @abstractmethod
    def __getitem__(self, key: Any) -> Any: ...

    @abstractmethod
    def concat(
        self,
        other: Self,
    ) -> Self: ...

    @abstractmethod
    def equals(
        self,
        other: Self,
    ) -> bool: ...

    def head(
        self,
        n_rows: int = 1,
    ) -> Self:
        return self[:n_rows]

    def tail(
        self,
        n_rows: int = 1,
    ) -> Self:
        if n_rows <= 0:
            return self[:0]
        return self[-n_rows:]

    def split(
        self,
        size: float = 0.8,
        is_shuffle: bool = False,
        stratify: np.ndarray | None = None,
        random_seed: int | None = None,
    ) -> tuple[Self, Self]:
        train_indices, test_indices = split_indices(
            n_rows=len(self),
            size=size,
            is_shuffle=is_shuffle,
            stratify=stratify,
            random_seed=random_seed,
        )
        return self[train_indices], self[test_indices]

    def shuffle(
        self,
        random_seed: int | None = None,
    ) -> Self:
        rng = np.random.default_rng(random_seed)
        indices = rng.permutation(len(self))
        return self[indices]

    def sample(
        self,
        n: int | None = None,
        frac: float | None = None,
        replace: bool = False,
        random_seed: int | None = None,
    ) -> Self:
        if (n is None) == (frac is None):
            raise ValueError("Specify exactly one of `n` or `frac`.")
        n_rows = len(self)
        if n is not None:
            k = n
        elif frac is not None:
            k = int(round(n_rows * frac))
        else:
            raise ValueError("Specify exactly one of `n` or `frac`.")
        if k < 0 or (not replace and k > n_rows):
            raise ValueError(f"Cannot sample {k} rows from {n_rows} rows (replace={replace}).")
        rng = np.random.default_rng(random_seed)
        indices = rng.choice(n_rows, size=k, replace=replace)
        return self[indices]

    @property
    @abstractmethod
    def shape(self) -> tuple[int, ...]: ...

    @abstractmethod
    def to_numpy(
        self,
        dtype: DataType | None = None,
    ) -> np.ndarray: ...

    @abstractmethod
    def to_tensor(
        self,
        dtype: DataType | None = None,
        device: torch.device | str | None = None,
    ) -> torch.Tensor: ...
