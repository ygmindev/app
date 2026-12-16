from __future__ import annotations

from pathlib import Path
from typing import Any, Self, Sequence, overload

import numpy as np
import torch
from lib_shared.core.constants import DataType
from lib_shared.core.utils.invalid_type_exception import InvalidTypeException

from lib_ai.core.utils.get_numpy_type import get_numpy_type
from lib_ai.core.utils.get_tensor_type import get_tensor_type
from lib_ai.data.base_data.base_data import BaseData
from lib_ai.data.matrix_data.constants import MatrixDataType

type MatrixDataKeyModel = (
    int | slice | Sequence[int] | Sequence[bool] | np.ndarray | torch.Tensor
)


class _MatrixData(BaseData[torch.Tensor | np.ndarray]):
    @overload
    def __getitem__(
        self,
        key: MatrixDataKeyModel,
    ) -> Self: ...

    def __getitem__(
        self,
        key: MatrixDataKeyModel,
    ) -> Self:
        if isinstance(key, int):
            n_rows = len(self)
            idx = key + n_rows if key < 0 else key
            if idx < 0 or idx >= n_rows:
                raise IndexError(
                    f"Index {key} is out of bounds for axis 0 with size {n_rows}"
                )
            return self._wrap(self.data[idx : idx + 1])

        if isinstance(key, slice):
            return self._wrap(self.data[key])

        if isinstance(self.data, torch.Tensor):
            if isinstance(key, torch.Tensor):
                idx_key: Any = key.to(device=self.data.device)
            elif isinstance(key, np.ndarray):
                idx_key = torch.as_tensor(key, device=self.data.device)
            elif isinstance(key, Sequence):
                idx_key = list(key)
            else:
                raise InvalidTypeException()
            return self._wrap(self.data[idx_key])

        if isinstance(self.data, np.ndarray):
            if isinstance(key, torch.Tensor):
                idx_key = key.detach().cpu().numpy()
            elif isinstance(key, np.ndarray):
                idx_key = key
            elif isinstance(key, Sequence):
                idx_key = list(key)
            else:
                raise InvalidTypeException()
            return self._wrap(self.data[idx_key])

        raise InvalidTypeException()

    @classmethod
    def from_array(
        cls,
        data: Sequence[Any] | np.ndarray | torch.Tensor,
        to: MatrixDataType = MatrixDataType.TENSOR,
    ) -> Self:
        match to:
            case MatrixDataType.TENSOR:
                result: torch.Tensor | np.ndarray = torch.as_tensor(data)
            case MatrixDataType.NUMPY:
                result = np.asarray(data)
            case _:
                raise InvalidTypeException()
        return cls.model_construct(data=result)

    @property
    def data_type(self) -> MatrixDataType:
        if isinstance(self.data, torch.Tensor):
            return MatrixDataType.TENSOR
        if isinstance(self.data, np.ndarray):
            return MatrixDataType.NUMPY
        raise InvalidTypeException()

    @property
    def device(self) -> torch.device | None:
        if isinstance(self.data, torch.Tensor):
            return self.data.device
        return None

    @property
    def dtype(self) -> torch.dtype | np.dtype[Any]:
        return self.data.dtype

    @property
    def has_nan(self) -> bool:
        if isinstance(self.data, torch.Tensor):
            if self.data.is_floating_point() or self.data.is_complex():
                return bool(torch.isnan(self.data).any().item())
            return False
        if isinstance(self.data, np.ndarray):
            if np.issubdtype(self.data.dtype, np.floating) or np.issubdtype(
                self.data.dtype, np.complexfloating
            ):
                return bool(np.isnan(self.data).any())
            return False
        raise InvalidTypeException()

    def concat(
        self,
        other: Self,
    ) -> Self:
        if isinstance(self.data, torch.Tensor):
            other_tensor = other.to_tensor(device=self.data.device)
            if other_tensor.dtype != self.data.dtype:
                other_tensor = other_tensor.to(dtype=self.data.dtype)
            return self._wrap(torch.cat([self.data, other_tensor], dim=0))
        if isinstance(self.data, np.ndarray):
            return self._wrap(np.concatenate([self.data, other.to_numpy()], axis=0))
        raise InvalidTypeException()

    def equals(
        self,
        other: Self,
    ) -> bool:
        if isinstance(self.data, torch.Tensor):
            other_tensor = other.to_tensor(device=self.data.device)
            return (
                self.data.shape == other_tensor.shape
                and self.data.dtype == other_tensor.dtype
                and self.data.equal(other_tensor)
            )
        if isinstance(self.data, np.ndarray):
            return np.array_equal(self.data, other.to_numpy())
        raise InvalidTypeException()

    @property
    def shape(self) -> tuple[int, ...]:
        return tuple(self.data.shape)

    def to_numpy(
        self,
        dtype: DataType | None = None,
    ) -> np.ndarray:
        to_type = get_numpy_type(dtype)
        if isinstance(self.data, torch.Tensor):
            arr = self.data.detach().cpu().numpy()
        elif isinstance(self.data, np.ndarray):
            arr = self.data
        else:
            raise InvalidTypeException()
        if to_type is not None:
            return arr.astype(to_type, copy=False)
        return arr

    def to_tensor(
        self,
        dtype: DataType | None = None,
        device: torch.device | str | None = None,
    ) -> torch.Tensor:
        to_type = get_tensor_type(dtype)
        if isinstance(self.data, torch.Tensor):
            if to_type is None and device is None:
                return self.data
            return self.data.to(device=device, dtype=to_type)
        if isinstance(self.data, np.ndarray):
            if not self.data.flags.writeable:
                return torch.tensor(self.data, dtype=to_type, device=device)
            return torch.as_tensor(self.data, dtype=to_type, device=device)
        raise InvalidTypeException()

    def save(self, pathname: str | Path) -> None:
        path = Path(pathname)
        suffix = path.suffix.lower()
        if suffix in (".pt", ".pth"):
            torch.save(self.to_tensor(), path)
        elif suffix == ".npy":
            np.save(path, self.to_numpy())
        else:
            raise ValueError(
                f"Unsupported extension '{suffix}' for MatrixData.save; "
                "use '.pt', '.pth', or '.npy'."
            )

    @classmethod
    def load(cls, pathname: str | Path) -> Self:
        path = Path(pathname)
        suffix = path.suffix.lower()
        if suffix in (".pt", ".pth"):
            data = torch.load(path, weights_only=True)
            return cls.model_construct(data=data)
        if suffix == ".npy":
            data = np.load(path)
            return cls.model_construct(data=data)
        raise ValueError(
            f"Unsupported extension '{suffix}' for MatrixData.load; "
            "use '.pt', '.pth', or '.npy'."
        )


class MatrixData(_MatrixData): ...
