from __future__ import annotations

import logging
from typing import Literal

import pandas as pd
import polars as pl
from prophet import Prophet

from lib_ai.data.table_data import TableData
from lib_ai.data.time_series_data import TimeSeriesData
from lib_ai.model.time_series.base_time_series_forecaster import (
    MEDIAN_QUANTILE,
    SERIES_ID_COLUMN,
    BaseTimeSeriesForecaster,
    quantile_column,
)


def _interval_width(quantile_levels: list[float]) -> float:
    others = sorted(q for q in quantile_levels if q != MEDIAN_QUANTILE)
    if len(others) >= 2:
        return float(others[-1] - others[0])
    return 0.8


class ProphetForecaster(BaseTimeSeriesForecaster):
    """
    Meta Prophet additive/multiplicative decomposable forecaster.

    Supports trend + weekly/yearly/daily seasonality and produces point (`q_0.5`)
    and interval (`yhat_lower` / `yhat_upper`) forecasts in the standard
    `BaseTimeSeriesForecaster` schema.
    """

    freq: str = "D"
    seasonality_mode: Literal["additive", "multiplicative"] = "additive"
    yearly_seasonality: bool | Literal["auto"] | int = "auto"
    weekly_seasonality: bool | Literal["auto"] | int = "auto"
    daily_seasonality: bool | Literal["auto"] | int = "auto"
    changepoint_prior_scale: float = 0.05

    def _forecast_single(
        self,
        df: pd.DataFrame,
        horizon: int,
        series_id: str,
        time_column: str,
    ) -> pl.DataFrame:
        logging.getLogger("cmdstanpy").setLevel(logging.WARNING)
        logging.getLogger("prophet").setLevel(logging.WARNING)

        interval_width = _interval_width(self.quantile_levels)
        model = Prophet(
            interval_width=interval_width,
            seasonality_mode=self.seasonality_mode,
            yearly_seasonality=self.yearly_seasonality,
            weekly_seasonality=self.weekly_seasonality,
            daily_seasonality=self.daily_seasonality,
            changepoint_prior_scale=self.changepoint_prior_scale,
        )
        model.fit(df)
        future = model.make_future_dataframe(
            periods=horizon,
            freq=self.freq,
            include_history=False,
        )
        pred = model.predict(future)

        columns: dict[str, list] = {
            SERIES_ID_COLUMN: [series_id] * len(pred),
            time_column: pred["ds"].tolist(),
        }
        for q in self.quantile_levels:
            if q == MEDIAN_QUANTILE:
                columns[quantile_column(q)] = pred["yhat"].tolist()
            elif q < MEDIAN_QUANTILE:
                columns[quantile_column(q)] = pred["yhat_lower"].tolist()
            else:
                columns[quantile_column(q)] = pred["yhat_upper"].tolist()

        return pl.DataFrame(columns)

    def forecast(
        self,
        context: TimeSeriesData,
        prediction_length: int | None = None,
    ) -> TableData:
        horizon = prediction_length or self.prediction_length
        time_column = context.time_column
        if self.context_length is not None and not context.group_columns:
            context = context.tail(self.context_length)

        if not context.group_columns:
            df = context.data.select(
                pl.col(time_column).alias("ds"),
                pl.col(self.target_column).cast(pl.Float64).alias("y"),
            ).to_pandas()
            df["ds"] = pd.to_datetime(df["ds"])
            out = self._forecast_single(df, horizon, "series", time_column)
            return TableData(data=out)

        parts: list[pl.DataFrame] = []
        for group_key, group_df in context.data.group_by(
            list(context.group_columns), maintain_order=True
        ):
            sid = "|".join(str(v) for v in group_key)
            pdf = group_df.select(
                pl.col(time_column).alias("ds"),
                pl.col(self.target_column).cast(pl.Float64).alias("y"),
            ).to_pandas()
            pdf["ds"] = pd.to_datetime(pdf["ds"])
            parts.append(self._forecast_single(pdf, horizon, sid, time_column))

        return TableData(data=pl.concat(parts))
