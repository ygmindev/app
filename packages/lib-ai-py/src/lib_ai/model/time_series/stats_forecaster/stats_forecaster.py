from __future__ import annotations

from abc import abstractmethod
from typing import Any, cast

import pandas as pd
import polars as pl
from statsforecast import StatsForecast
from statsforecast.models import (
    MSTL,
    AutoARIMA,
    AutoETS,
    AutoTheta,
    SeasonalNaive,
)

from lib_ai.data.table_data import TableData
from lib_ai.data.time_series_data import TimeSeriesData
from lib_ai.model.time_series.base_time_series_forecaster import (
    MEDIAN_QUANTILE,
    SERIES_ID_COLUMN,
    BaseTimeSeriesForecaster,
    quantile_column,
)

_MODEL_ALIAS = "forecast"


def _prediction_interval_levels(quantile_levels: list[float]) -> list[int]:
    """Convert quantile levels (e.g. [0.1, 0.5, 0.9]) to StatsForecast % levels."""
    levels: set[int] = set()
    for q in quantile_levels:
        if q == MEDIAN_QUANTILE:
            continue
        pct = round(abs(1.0 - 2.0 * q) * 100)
        if pct > 0:
            levels.add(pct)
    return sorted(levels)


class StatsForecaster(BaseTimeSeriesForecaster):
    """Base wrapper around Nixtla's `StatsForecast` models."""

    freq: str = "D"
    season_length: int = 7

    @abstractmethod
    def _build_model(self) -> Any:
        """Return a configured `statsforecast.models` instance with `_MODEL_ALIAS`."""

    def forecast(
        self,
        context: TimeSeriesData,
        prediction_length: int | None = None,
    ) -> TableData:
        horizon = prediction_length or self.prediction_length
        time_column = context.time_column
        if self.context_length is not None and not context.group_columns:
            context = context.tail(self.context_length)

        if context.group_columns:
            series_id = pl.concat_str(
                [pl.col(c).cast(pl.Utf8) for c in context.group_columns],
                separator="|",
            )
        else:
            series_id = pl.lit("series")

        frame = context.data.select(
            series_id.alias("unique_id"),
            pl.col(time_column).alias("ds"),
            pl.col(self.target_column).cast(pl.Float64).alias("y"),
        ).to_pandas()
        frame["ds"] = pd.to_datetime(frame["ds"])

        sf = StatsForecast(models=[self._build_model()], freq=self.freq)
        levels = _prediction_interval_levels(self.quantile_levels)
        predicted = sf.forecast(df=frame, h=horizon, level=levels or None)

        pl_pred = pl.from_pandas(cast(pd.DataFrame, predicted))
        select_exprs: list[pl.Expr] = [
            pl.col("unique_id").alias(SERIES_ID_COLUMN),
            pl.col("ds").alias(time_column),
        ]
        for q in self.quantile_levels:
            if q == MEDIAN_QUANTILE:
                col_name = _MODEL_ALIAS
            else:
                pct = round(abs(1.0 - 2.0 * q) * 100)
                side = "lo" if q < MEDIAN_QUANTILE else "hi"
                col_name = f"{_MODEL_ALIAS}-{side}-{pct}"
            select_exprs.append(pl.col(col_name).alias(quantile_column(q)))

        return TableData(data=pl_pred.select(select_exprs))


class SeasonalNaiveForecaster(StatsForecaster):
    """Repeats the value from `season_length` steps ago."""

    def _build_model(self) -> Any:
        return SeasonalNaive(season_length=self.season_length, alias=_MODEL_ALIAS)


class AutoEtsForecaster(StatsForecaster):
    """Automatic Error-Trend-Seasonality exponential smoothing (Holt-Winters family)."""

    def _build_model(self) -> Any:
        return AutoETS(season_length=self.season_length, alias=_MODEL_ALIAS)


class AutoArimaForecaster(StatsForecaster):
    """Automatic seasonal ARIMA (Hyndman-Khandakar stepwise selection)."""

    def _build_model(self) -> Any:
        return AutoARIMA(season_length=self.season_length, alias=_MODEL_ALIAS)


class AutoThetaForecaster(StatsForecaster):
    """Automatic Theta method (classic M3/M4 forecasting benchmark)."""

    def _build_model(self) -> Any:
        return AutoTheta(season_length=self.season_length, alias=_MODEL_ALIAS)


class MstlForecaster(StatsForecaster):
    """Multiple Seasonal-Trend decomposition with LOESS + ETS trend forecaster."""

    season_lengths: int | list[int] = 7

    def _build_model(self) -> Any:
        return MSTL(season_length=self.season_lengths, alias=_MODEL_ALIAS)
