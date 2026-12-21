from __future__ import annotations

from pathlib import Path
from typing import Any, Literal, Mapping, Self, Sequence

import numpy as np
import polars as pl
import torch
from lib_shared.core.constants import DataType
from pydantic import model_validator

from lib_ai.core.utils.get_tensor_type import get_tensor_type
from lib_ai.data.matrix_data import MatrixData
from lib_ai.data.table_data import TableData

type ResampleAgg = Literal["mean", "sum", "first", "last", "min", "max"]
type RollingAgg = Literal["mean", "std", "sum", "min", "max"]
type FillStrategy = Literal["forward", "backward", "interpolate", "zero"]


class _TimeSeriesData(TableData):
    time_column: str
    group_columns: tuple[str, ...] = ()

    @model_validator(mode="after")
    def _validate_and_sort(self) -> Self:
        cols = set(self.data.columns)
        if self.time_column not in cols:
            raise ValueError(
                f"time_column '{self.time_column}' not found in columns {self.data.columns}."
            )
        missing_groups = [g for g in self.group_columns if g not in cols]
        if missing_groups:
            raise ValueError(
                f"group_columns {missing_groups} not found in columns {self.data.columns}."
            )
        if self.time_column in self.group_columns:
            raise ValueError("time_column cannot also be in group_columns.")

        sort_cols = [*self.group_columns, self.time_column]
        if not self.data.is_empty():
            if not self.group_columns and self.data[self.time_column].is_sorted():
                return self
            self.data = self.data.sort(sort_cols)
        return self

    @property
    def value_columns(self) -> list[str]:
        excluded = {self.time_column, *self.group_columns}
        return [c for c in self.data.columns if c not in excluded]

    @property
    def start_time(self) -> Any:
        if self.is_empty:
            return None
        return self.data[self.time_column].min()

    @property
    def end_time(self) -> Any:
        if self.is_empty:
            return None
        return self.data[self.time_column].max()

    @classmethod
    def from_table(
        cls,
        table: TableData,
        time_column: str,
        group_columns: Sequence[str] = (),
    ) -> Self:
        return cls(
            data=table.to_dataframe(),
            time_column=time_column,
            group_columns=tuple(group_columns),
        )

    @classmethod
    def from_dict(
        cls,
        data: Mapping[str, Sequence[Any]],
    ) -> Self:
        raise TypeError("Use TimeSeriesData.from_time_dict(..., time_column=...) instead.")

    @classmethod
    def from_csv(
        cls,
        pathname: str | Path,
        null_values: Sequence[str] | None = ("NA",),
        **kwargs: Any,
    ) -> Self:
        raise TypeError("Use TimeSeriesData.from_time_csv(..., time_column=...) instead.")

    @classmethod
    def from_parquet(
        cls,
        pathname: str | Path,
        **kwargs: Any,
    ) -> Self:
        raise TypeError("Use TimeSeriesData.from_time_parquet(..., time_column=...) instead.")

    @classmethod
    def from_time_dict(
        cls,
        data: Mapping[str, Sequence[Any]],
        time_column: str,
        group_columns: Sequence[str] = (),
    ) -> Self:
        return cls(
            data=pl.DataFrame(data),
            time_column=time_column,
            group_columns=tuple(group_columns),
        )

    @classmethod
    def from_time_csv(
        cls,
        pathname: str | Path,
        time_column: str,
        group_columns: Sequence[str] = (),
        null_values: Sequence[str] | None = ("NA",),
        try_parse_dates: bool = True,
        **kwargs: Any,
    ) -> Self:
        df = pl.read_csv(
            pathname,
            null_values=list(null_values) if null_values is not None else None,
            try_parse_dates=try_parse_dates,
            **kwargs,
        )
        return cls(
            data=df,
            time_column=time_column,
            group_columns=tuple(group_columns),
        )

    @classmethod
    def from_time_parquet(
        cls,
        pathname: str | Path,
        time_column: str,
        group_columns: Sequence[str] = (),
        **kwargs: Any,
    ) -> Self:
        return cls(
            data=pl.read_parquet(pathname, **kwargs),
            time_column=time_column,
            group_columns=tuple(group_columns),
        )

    def select(  # ty: ignore[incompatible-method-override]
        self,
        columns: Sequence[str],
    ) -> Self | TableData:
        selected = list(columns)
        df = self.data.select(selected)
        required = {self.time_column, *self.group_columns}
        if not required.issubset(selected):
            return TableData.model_construct(data=df)
        return self._wrap(df)

    def drop_columns(self, columns: Sequence[str]) -> Self:
        protected = {self.time_column, *self.group_columns}
        overlap = protected.intersection(columns)
        if overlap:
            raise ValueError(
                f"Cannot drop protected time/group columns {sorted(overlap)} from TimeSeriesData."
            )
        return self._wrap(self.data.drop(columns))

    def concat(self, other: Self) -> Self:
        if self.time_column != other.time_column:
            raise ValueError(
                f"Cannot concat TimeSeriesData with different time_columns: "
                f"'{self.time_column}' vs '{other.time_column}'."
            )
        if self.group_columns != other.group_columns:
            raise ValueError(
                f"Cannot concat TimeSeriesData with different group_columns: "
                f"{self.group_columns} vs {other.group_columns}."
            )
        sort_cols = [*self.group_columns, self.time_column]
        return self._wrap(pl.concat([self.data, other.data]).sort(sort_cols))

    def equals(self, other: Self) -> bool:
        return (
            self.time_column == other.time_column
            and self.group_columns == other.group_columns
            and self.data.equals(other.data)
        )

    def shuffle(self, random_seed: int | None = None) -> Self:
        raise ValueError("Cannot shuffle TimeSeriesData because row order is temporal.")

    def split(
        self,
        size: float = 0.8,
        is_shuffle: bool = False,
        stratify: np.ndarray | None = None,
        random_seed: int | None = None,
    ) -> tuple[Self, Self]:
        if is_shuffle:
            raise ValueError(
                "Cannot shuffle a TimeSeriesData split; "
                "set is_shuffle=False to prevent lookahead leakage."
            )
        if stratify is not None:
            raise ValueError("Stratified splitting is not supported on TimeSeriesData.")
        if not 0.0 < size < 1.0:
            raise ValueError(f"size must be in (0, 1), got {size}.")

        if self.group_columns:
            unique_times = self.data[self.time_column].unique(maintain_order=False).sort()
            if len(unique_times) == 0:
                empty = self._wrap(self.data.head(0))
                return empty, empty
            cutoff_idx = max(1, int(len(unique_times) * size))
            if cutoff_idx >= len(unique_times):
                cutoff_idx = len(unique_times) - 1
            cutoff = unique_times[cutoff_idx - 1]
            return self.split_by_time(cutoff, inclusive_train=True)

        return super().split(
            size=size,
            is_shuffle=False,
            stratify=None,
            random_seed=random_seed,
        )

    def split_by_time(
        self,
        cutoff: Any,
        inclusive_train: bool = True,
    ) -> tuple[Self, Self]:
        time_col = pl.col(self.time_column)
        if inclusive_train:
            train_df = self.data.filter(time_col <= cutoff)
            test_df = self.data.filter(time_col > cutoff)
        else:
            train_df = self.data.filter(time_col < cutoff)
            test_df = self.data.filter(time_col >= cutoff)
        return self._wrap(train_df), self._wrap(test_df)

    def between(
        self,
        start: Any | None = None,
        end: Any | None = None,
    ) -> Self:
        expr: pl.Expr | None = None
        if start is not None:
            expr = pl.col(self.time_column) >= start
        if end is not None:
            end_expr = pl.col(self.time_column) <= end
            expr = end_expr if expr is None else (expr & end_expr)
        if expr is None:
            return self
        return self._wrap(self.data.filter(expr))

    def _resolve_target_columns(
        self,
        columns: Sequence[str] | None,
    ) -> list[str]:
        return list(columns) if columns is not None else self.value_columns

    def _over(self, expr: pl.Expr) -> pl.Expr:
        if self.group_columns:
            return expr.over(list(self.group_columns))
        return expr

    def lag(
        self,
        periods: int | Sequence[int] = 1,
        columns: Sequence[str] | None = None,
    ) -> Self:
        target_cols = self._resolve_target_columns(columns)
        period_list = [periods] if isinstance(periods, int) else list(periods)
        exprs = [
            self._over(pl.col(col).shift(p)).alias(f"{col}_lag_{p}")
            for col in target_cols
            for p in period_list
        ]
        return self._wrap(self.data.with_columns(exprs))

    def diff(
        self,
        periods: int = 1,
        columns: Sequence[str] | None = None,
    ) -> Self:
        target_cols = self._resolve_target_columns(columns)
        exprs = [
            self._over(pl.col(col).diff(n=periods)).alias(f"{col}_diff_{periods}")
            for col in target_cols
        ]
        return self._wrap(self.data.with_columns(exprs))

    def pct_change(
        self,
        periods: int = 1,
        columns: Sequence[str] | None = None,
    ) -> Self:
        target_cols = self._resolve_target_columns(columns)
        exprs = [
            self._over(pl.col(col).pct_change(n=periods)).alias(f"{col}_pct_{periods}")
            for col in target_cols
        ]
        return self._wrap(self.data.with_columns(exprs))

    def rolling(
        self,
        window_size: int,
        agg: RollingAgg = "mean",
        columns: Sequence[str] | None = None,
    ) -> Self:
        target_cols = self._resolve_target_columns(columns)
        exprs: list[pl.Expr] = []
        for col in target_cols:
            c = pl.col(col)
            match agg:
                case "mean":
                    r = c.rolling_mean(window_size=window_size)
                case "std":
                    r = c.rolling_std(window_size=window_size)
                case "sum":
                    r = c.rolling_sum(window_size=window_size)
                case "min":
                    r = c.rolling_min(window_size=window_size)
                case "max":
                    r = c.rolling_max(window_size=window_size)
                case _:
                    raise ValueError(f"Unsupported rolling agg '{agg}'.")
            exprs.append(self._over(r).alias(f"{col}_roll_{agg}_{window_size}"))
        return self._wrap(self.data.with_columns(exprs))

    def fill_missing(
        self,
        strategy: FillStrategy = "forward",
        columns: Sequence[str] | None = None,
    ) -> Self:
        target_cols = self._resolve_target_columns(columns)
        exprs: list[pl.Expr] = []
        for col in target_cols:
            c = pl.col(col)
            match strategy:
                case "forward":
                    e = c.forward_fill()
                case "backward":
                    e = c.backward_fill()
                case "interpolate":
                    e = c.interpolate()
                case "zero":
                    e = c.fill_null(0)
                case _:
                    raise ValueError(f"Unsupported fill strategy '{strategy}'.")
            exprs.append(self._over(e).alias(col))
        return self._wrap(self.data.with_columns(exprs))

    def resample(
        self,
        every: str,
        agg: ResampleAgg = "last",
        columns: Sequence[str] | None = None,
    ) -> Self:
        target_cols = self._resolve_target_columns(columns)
        agg_exprs: list[pl.Expr] = []
        for col in target_cols:
            c = pl.col(col)
            match agg:
                case "mean":
                    e = c.mean()
                case "sum":
                    e = c.sum()
                case "first":
                    e = c.first()
                case "last":
                    e = c.last()
                case "min":
                    e = c.min()
                case "max":
                    e = c.max()
                case _:
                    raise ValueError(f"Unsupported resample agg '{agg}'.")
            agg_exprs.append(e.alias(col))

        group_by = list(self.group_columns) if self.group_columns else None
        resampled = (
            self.data.group_by_dynamic(
                index_column=self.time_column,
                every=every,
                group_by=group_by,
            )
            .agg(agg_exprs)
            .sort([*self.group_columns, self.time_column])
        )
        return self._wrap(resampled)

    def to_matrix(
        self,
        columns: Sequence[str] | None = None,
        dtype: DataType | None = DataType.FLOAT,
        device: torch.device | str | None = None,
        strict: bool = True,
    ) -> MatrixData:
        target_cols = list(columns) if columns is not None else self.value_columns
        return super().to_matrix(
            columns=target_cols,
            dtype=dtype,
            device=device,
            strict=strict,
        )

    def to_windows(
        self,
        window_size: int,
        horizon: int = 1,
        stride: int = 1,
        feature_columns: Sequence[str] | None = None,
        target_columns: Sequence[str] | None = None,
        dtype: DataType | None = DataType.FLOAT,
        device: torch.device | str | None = None,
    ) -> tuple[MatrixData, MatrixData]:
        if window_size <= 0 or horizon <= 0 or stride <= 0:
            raise ValueError("window_size, horizon, and stride must all be positive.")

        feat_cols = list(feature_columns) if feature_columns is not None else self.value_columns
        tgt_cols = list(target_columns) if target_columns is not None else feat_cols

        total_span = window_size + horizon
        x_chunks: list[np.ndarray] = []
        y_chunks: list[np.ndarray] = []

        if self.group_columns:
            partitions = self.data.partition_by(list(self.group_columns), maintain_order=True)
        else:
            partitions = [self.data]

        for part in partitions:
            n = len(part)
            if n < total_span:
                continue
            feat_arr = part.select(feat_cols).to_numpy()
            tgt_arr = part.select(tgt_cols).to_numpy()

            x_win = np.lib.stride_tricks.sliding_window_view(
                feat_arr[: n - horizon], window_shape=window_size, axis=0
            )[::stride]
            x_win = np.swapaxes(x_win, 1, 2)

            y_win = np.lib.stride_tricks.sliding_window_view(
                tgt_arr[window_size:], window_shape=horizon, axis=0
            )[::stride]
            y_win = np.swapaxes(y_win, 1, 2)

            x_chunks.append(x_win)
            y_chunks.append(y_win)

        if not x_chunks:
            x_np = np.empty((0, window_size, len(feat_cols)), dtype=np.float32)
            y_np = np.empty((0, horizon, len(tgt_cols)), dtype=np.float32)
        else:
            x_np = np.ascontiguousarray(np.concatenate(x_chunks, axis=0))
            y_np = np.ascontiguousarray(np.concatenate(y_chunks, axis=0))

        to_type = get_tensor_type(dtype)
        return (
            MatrixData.model_construct(data=torch.as_tensor(x_np, dtype=to_type, device=device)),
            MatrixData.model_construct(data=torch.as_tensor(y_np, dtype=to_type, device=device)),
        )


class TimeSeriesData(_TimeSeriesData): ...
