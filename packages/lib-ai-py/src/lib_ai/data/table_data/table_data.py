from __future__ import annotations

from pathlib import Path
from typing import Any, Callable, Mapping, Self, Sequence, overload

import numpy as np
import polars as pl
import torch
from lib_shared.core.constants import DataType
from lib_shared.core.utils.invalid_type_exception import InvalidTypeException

from lib_ai.core.utils.get_numpy_type import get_numpy_type
from lib_ai.core.utils.get_tensor_type import get_tensor_type
from lib_ai.data.base_data.base_data import BaseData
from lib_ai.data.matrix_data import MatrixData

type TableDataRowKeyModel = (
    int | slice | Sequence[int] | Sequence[bool] | np.ndarray | pl.Series
)

type TableDataKeyModel = (
    TableDataRowKeyModel | Sequence[str] | tuple[TableDataRowKeyModel, Sequence[str]]
)

_POLARS_TYPE_MAP: dict[DataType, type[pl.DataType]] = {
    DataType.FLOAT: pl.Float32,
    DataType.FLOAT32: pl.Float32,
    DataType.FLOAT64: pl.Float64,
    DataType.INT: pl.Int32,
    DataType.INT32: pl.Int32,
    DataType.INT64: pl.Int64,
    DataType.LONG: pl.Int64,
    DataType.BOOL: pl.Boolean,
    DataType.STRING: pl.String,
}


def _is_bool_sequence(seq: Sequence[Any]) -> bool:
    return len(seq) > 0 and all(isinstance(v, (bool, np.bool_)) for v in seq)


def _is_str_sequence(seq: Sequence[Any]) -> bool:
    return len(seq) > 0 and all(isinstance(v, str) for v in seq)


class _TableData(BaseData[pl.DataFrame]):
    @overload
    def __getitem__(
        self,
        key: str,
    ) -> MatrixData: ...

    @overload
    def __getitem__(
        self,
        key: tuple[int, str],
    ) -> Any: ...

    @overload
    def __getitem__(
        self,
        key: TableDataKeyModel,
    ) -> Self: ...

    def __getitem__(
        self,
        key: str | tuple[int, str] | TableDataKeyModel,
    ) -> MatrixData | Self | Any:
        if isinstance(key, str):
            return MatrixData.model_construct(data=self.data[key].to_numpy())

        if isinstance(key, tuple) and len(key) == 2:
            row_key, col_key = key
            if isinstance(row_key, int) and isinstance(col_key, str):
                return self.data[row_key, col_key]
            if isinstance(col_key, Sequence) and not isinstance(col_key, str):
                return self._slice_rows(row_key).select(col_key)

        if isinstance(key, Sequence) and _is_str_sequence(key):
            return self.select(key)

        return self._slice_rows(key)

    def _slice_rows(self, key: Any) -> Self:
        if isinstance(key, int):
            n_rows = len(self)
            idx = key + n_rows if key < 0 else key
            if idx < 0 or idx >= n_rows:
                raise IndexError(
                    f"Index {key} is out of bounds for axis 0 with size {n_rows}"
                )
            return self._wrap(self.data.slice(idx, 1))

        if isinstance(key, slice):
            return self._wrap(self.data[key])

        if isinstance(key, pl.Series):
            if key.dtype == pl.Boolean:
                return self._wrap(self.data.filter(key))
            return self._wrap(self.data[key])

        if isinstance(key, np.ndarray):
            if key.dtype == np.bool_:
                return self._wrap(self.data.filter(pl.Series(key)))
            return self._wrap(self.data[key])

        if isinstance(key, Sequence):
            if _is_bool_sequence(key):
                return self._wrap(self.data.filter(pl.Series(key)))
            return self._wrap(self.data[list(key)])

        raise InvalidTypeException()

    @property
    def columns(self) -> list[str]:
        return self.data.columns

    @property
    def dtypes(self) -> dict[str, pl.DataType]:
        return dict(self.data.schema)

    @property
    def has_nulls(self) -> bool:
        return any(s.null_count() > 0 for s in self.data.get_columns())

    def select(self, columns: Sequence[str]) -> Self:
        return self._wrap(self.data.select(list(columns)))

    def filter(self, predicate: pl.Expr) -> Self:
        return self._wrap(self.data.filter(predicate))

    def with_column(self, column: str, expr: pl.Expr) -> Self:
        return self._wrap(self.data.with_columns(expr.alias(column)))

    def concat(
        self,
        other: Self,
    ) -> Self:
        return self._wrap(pl.concat([self.data, other.data]))

    def drop_columns(self, columns: Sequence[str]) -> Self:
        return self._wrap(self.data.drop(columns))

    def drop_na(self, subset: Sequence[str] | None = None) -> Self:
        return self._wrap(self.data.drop_nulls(subset=subset))

    def equals(self, other: Self) -> bool:
        return self.data.equals(other.data)

    @classmethod
    def from_csv(
        cls,
        pathname: str | Path,
        null_values: Sequence[str] | None = ("NA",),
        **kwargs: Any,
    ) -> Self:
        df = pl.read_csv(
            pathname,
            null_values=list(null_values) if null_values is not None else None,
            **kwargs,
        )
        return cls.model_construct(data=df)

    @classmethod
    def from_parquet(
        cls,
        pathname: str | Path,
        **kwargs: Any,
    ) -> Self:
        return cls.model_construct(data=pl.read_parquet(pathname, **kwargs))

    @classmethod
    def from_dict(
        cls,
        data: Mapping[str, Sequence[Any]],
    ) -> Self:
        return cls.model_construct(data=pl.DataFrame(data))

    @classmethod
    def from_matrix(
        cls,
        matrix: MatrixData,
        columns: Sequence[str] | None = None,
    ) -> Self:
        arr = matrix.to_numpy()
        if arr.ndim == 1:
            arr = arr.reshape(-1, 1)
        if arr.ndim != 2:
            raise ValueError(
                f"TableData.from_matrix requires a 1D or 2D MatrixData, "
                f"got {arr.ndim}D."
            )
        schema = (
            list(columns)
            if columns is not None
            else [f"col_{i}" for i in range(arr.shape[1])]
        )
        return cls.model_construct(data=pl.DataFrame(arr, schema=schema))

    def to_csv(self, pathname: str | Path, **kwargs: Any) -> None:
        self.data.write_csv(pathname, **kwargs)

    def to_parquet(self, pathname: str | Path, **kwargs: Any) -> None:
        self.data.write_parquet(pathname, **kwargs)

    def map(
        self,
        column: str,
        func: Callable[[Any], Any],
        columns: Sequence[str] | None = None,
        return_dtype: pl.DataType | type[pl.DataType] | None = None,
    ) -> Self:
        source_expr = (
            pl.struct(list(columns)) if columns is not None else pl.struct(pl.all())
        )
        return self._wrap(
            self.data.with_columns(
                source_expr.map_elements(func, return_dtype=return_dtype).alias(column)
            )
        )

    @property
    def shape(self) -> tuple[int, ...]:
        return self.data.shape

    def to_numpy(
        self,
        dtype: DataType | None = None,
    ) -> np.ndarray:
        arr = self.data.to_numpy()
        to_type = get_numpy_type(dtype)
        if to_type is not None:
            return arr.astype(to_type, copy=False)
        return arr

    def to_tensor(
        self,
        dtype: DataType | None = None,
        device: torch.device | str | None = None,
    ) -> torch.Tensor:
        tensor = self.data.to_torch()
        to_type = get_tensor_type(dtype)
        if to_type is not None or device is not None:
            return tensor.to(device=device, dtype=to_type)
        return tensor

    def to_dataframe(self) -> pl.DataFrame:
        return self.data

    def to_matrix(
        self,
        columns: Sequence[str] | None = None,
        dtype: DataType | None = DataType.FLOAT,
        device: torch.device | str | None = None,
        strict: bool = True,
    ) -> MatrixData:
        df = self.data.select(list(columns)) if columns is not None else self.data
        if strict:
            non_numeric = [
                col.name
                for col in df.get_columns()
                if not (col.dtype.is_numeric() or col.dtype == pl.Boolean)
            ]
            if non_numeric:
                raise TypeError(
                    f"Cannot convert non-numeric columns {non_numeric} to MatrixData "
                    "with strict=True. Select numeric columns explicitly or pass "
                    "strict=False."
                )

        if dtype is not None:
            pl_dtype = _POLARS_TYPE_MAP.get(dtype)
            if pl_dtype is None:
                raise InvalidTypeException()
            df = df.select(pl.all().cast(pl_dtype, strict=strict))

        tensor = df.to_torch()
        to_type = get_tensor_type(dtype)
        if to_type is not None or device is not None:
            tensor = tensor.to(device=device, dtype=to_type)
        return MatrixData.model_construct(data=tensor)


class TableData(_TableData): ...
