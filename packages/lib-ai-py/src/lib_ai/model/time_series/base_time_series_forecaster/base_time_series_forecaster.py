from __future__ import annotations

import math
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any

from lib_shared.core.utils.base_model.base_model import BaseModel
from pydantic import model_validator

from lib_ai.data.table_data import TableData
from lib_ai.data.time_series_data import TimeSeriesData

MEDIAN_QUANTILE = 0.5
SERIES_ID_COLUMN = "series_id"


def quantile_column(level: float) -> str:
    return f"q_{level}"


class BacktestResult(BaseModel):
    """Per-fold and mean MAE / RMSE of a rolling-origin backtest."""

    mae: list[float]
    average: float
    rmse: list[float] = []
    average_rmse: float = 0.0


class BaseTimeSeriesForecaster(BaseModel, ABC):
    """
    Base for multi-step time-series forecasters (statistical, neural, or foundation).

    `forecast` takes a historical `TimeSeriesData` context and returns a `TableData`
    with the time column plus one `q_<level>` column per quantile (e.g. `q_0.5` for
    the point/median forecast). `backtest` runs a rolling-origin evaluation over
    `n_splits` folds respecting time order.
    """

    target_column: str
    prediction_length: int
    quantile_levels: list[float] = [0.1, 0.5, 0.9]
    context_length: int | None = None

    @model_validator(mode="after")
    def _validate(self):
        if self.prediction_length <= 0:
            raise ValueError("prediction_length must be positive")
        if MEDIAN_QUANTILE not in self.quantile_levels:
            raise ValueError(
                f"quantile_levels must include {MEDIAN_QUANTILE} (the point forecast)"
            )
        return self

    @abstractmethod
    def forecast(
        self,
        context: TimeSeriesData,
        prediction_length: int | None = None,
    ) -> TableData:
        """Forecast the `prediction_length` steps that follow `context`."""

    def backtest(
        self,
        series: TimeSeriesData,
        n_splits: int = 5,
    ) -> BacktestResult:
        """
        Rolling-origin evaluation: each fold forecasts the next `prediction_length`
        rows from the history before it, ordered oldest to newest.
        """
        if series.group_columns:
            raise NotImplementedError("backtest supports a single series only")
        if n_splits <= 0:
            raise ValueError("n_splits must be positive")

        horizon = self.prediction_length
        n_rows = series.data.height
        first_cutoff = n_rows - n_splits * horizon
        if first_cutoff < 1:
            raise ValueError(
                f"series has {n_rows} rows, too short for {n_splits} folds "
                f"of horizon {horizon}"
            )

        maes: list[float] = []
        rmses: list[float] = []
        for fold in range(n_splits):
            cutoff = first_cutoff + fold * horizon
            context = series.head(cutoff)
            actual = series.data[cutoff : cutoff + horizon][self.target_column]
            predicted = self.forecast(context, horizon).data[
                quantile_column(MEDIAN_QUANTILE)
            ]
            diff = predicted - actual
            maes.append(float(diff.abs().mean()))
            rmses.append(math.sqrt(float((diff**2).mean())))

        return BacktestResult(
            mae=maes,
            average=sum(maes) / len(maes),
            rmse=rmses,
            average_rmse=sum(rmses) / len(rmses),
        )

    def visualize(
        self,
        context: TimeSeriesData,
        forecast: TableData | None = None,
        actual: TimeSeriesData | None = None,
        prediction_length: int | None = None,
        title: str | None = None,
        save_path: str | Path | None = None,
        show: bool = True,
    ) -> Any:
        """
        Plot historical context, predicted forecast (with quantile band), and
        optional actual future values overlaid on the forecast horizon.
        """
        if context.group_columns:
            raise NotImplementedError("visualize supports a single series only")

        import matplotlib.pyplot as plt

        horizon = prediction_length or (
            actual.data.height if actual is not None else self.prediction_length
        )
        if forecast is None:
            forecast = self.forecast(context, prediction_length=horizon)

        time_col = context.time_column
        hist_x = context.data[time_col].to_list()
        hist_y = context.data[self.target_column].to_list()

        pred_df = forecast.data
        pred_x = pred_df[time_col].to_list()
        pred_y = pred_df[quantile_column(MEDIAN_QUANTILE)].to_list()

        fig, ax = plt.subplots(figsize=(10, 4.5))
        ax.plot(hist_x, hist_y, label="Historical", color="tab:blue", linewidth=1.6)

        if actual is not None:
            act_x = actual.data[time_col].to_list()
            act_y = actual.data[self.target_column].to_list()
            ax.plot(act_x, act_y, label="Actual", color="tab:green", linewidth=1.6)

        ax.plot(
            pred_x,
            pred_y,
            label="Predicted (median)",
            color="tab:orange",
            linestyle="--",
            linewidth=1.8,
        )

        other_quantiles = sorted(
            q for q in self.quantile_levels if q != MEDIAN_QUANTILE
        )
        if len(other_quantiles) >= 2:
            lo_q, hi_q = other_quantiles[0], other_quantiles[-1]
            lo_col, hi_col = quantile_column(lo_q), quantile_column(hi_q)
            if lo_col in pred_df.columns and hi_col in pred_df.columns:
                ax.fill_between(
                    pred_x,
                    pred_df[lo_col].to_list(),
                    pred_df[hi_col].to_list(),
                    color="tab:orange",
                    alpha=0.2,
                    label=f"Interval ({lo_q}–{hi_q})",
                )

        if hist_x:
            ax.axvline(hist_x[-1], color="gray", linestyle=":", linewidth=1.0)

        ax.set_title(title or f"{type(self).__name__} Forecast")
        ax.set_xlabel(time_col)
        ax.set_ylabel(self.target_column)
        ax.legend()
        ax.grid(True, alpha=0.3)
        fig.tight_layout()

        if save_path is not None:
            fig.savefig(save_path, bbox_inches="tight")
        if show:
            plt.show()
        return fig
