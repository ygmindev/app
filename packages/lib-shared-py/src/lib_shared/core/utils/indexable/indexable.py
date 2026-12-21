from __future__ import annotations

from typing import Any, Protocol, Sequence, overload

from numpy import ndarray

type IndexableSingleKeyModel = int

type IndexableMultiKeyModel = Sequence[int] | slice | ndarray


class Indexable[TType](Protocol):
    @overload
    def __getitem__(
        self,
        key: IndexableSingleKeyModel,
    ) -> Any: ...

    @overload
    def __getitem__(
        self,
        key: IndexableMultiKeyModel,
    ) -> TType: ...

    def __len__(self) -> int: ...
