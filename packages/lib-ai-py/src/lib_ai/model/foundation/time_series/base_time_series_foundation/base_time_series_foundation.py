from __future__ import annotations

from lib_ai.model.time_series.base_time_series_forecaster import (
    MEDIAN_QUANTILE,
    BacktestResult,
    BaseTimeSeriesForecaster,
    quantile_column,
)


class BaseTimeSeriesFoundation(BaseTimeSeriesForecaster):
    """
    Base for pretrained, zero-shot time-series foundation models (e.g. Chronos-2).

    Inherits `forecast` and rolling-origin `backtest` from `BaseTimeSeriesForecaster`
    so foundation models and classical statistical forecasters share one interface.
    """


__all__ = [
    "MEDIAN_QUANTILE",
    "BacktestResult",
    "BaseTimeSeriesFoundation",
    "quantile_column",
]
