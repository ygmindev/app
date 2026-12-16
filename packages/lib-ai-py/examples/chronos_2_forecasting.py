"""Multi-step time series forecasting benchmark: Statistical vs Chronos-2.

Generates a synthetic daily time series (trend + weekly/annual seasonality + AR(1)
noise), splits chronologically into train+val (80%) and held-out test (20%),
evaluates five industry-standard statistical forecasters (`SeasonalNaive`,
`AutoETS`, `AutoARIMA`, `AutoTheta`, `MSTL`) alongside zero-shot `Chronos-2`
using 5-fold rolling-origin backtesting (`horizon=30` days) and a held-out
multi-step forecast over the entire test window, and prints a pandas DataFrame
comparing all models.

Run:
    run rp --app=lib_ai --patterns="examples/chronos_2_forecasting.py"
"""

from __future__ import annotations

import math
from datetime import date, timedelta

import numpy as np
import pandas as pd

from lib_ai.data.time_series_data import TimeSeriesData
from lib_ai.model.foundation.time_series.chronos_2 import Chronos2
from lib_ai.model.time_series.base_time_series_forecaster import (
    BaseTimeSeriesForecaster,
)
from lib_ai.model.time_series.prophet_forecaster import ProphetForecaster
from lib_ai.model.time_series.stats_forecaster import (
    AutoArimaForecaster,
    AutoEtsForecaster,
    AutoThetaForecaster,
    MstlForecaster,
    SeasonalNaiveForecaster,
)

def _generate_daily_series(n_days: int = 365, seed: int = 42) -> TimeSeriesData:
    rng = np.random.default_rng(seed)
    start = date(2025, 1, 1)
    dates = [start + timedelta(days=i) for i in range(n_days)]
    t = np.arange(n_days, dtype=np.float64)

    trend = 0.05 * t
    weekly = 3.0 * np.sin(2.0 * np.pi * t / 7.0)
    annual = 8.0 * np.sin(2.0 * np.pi * t / 365.0)
    noise = np.zeros(n_days, dtype=np.float64)
    eps = rng.normal(0.0, 0.8, size=n_days)
    for i in range(1, n_days):
        noise[i] = 0.6 * noise[i - 1] + eps[i]

    value = 100.0 + trend + weekly + annual + noise
    return TimeSeriesData.from_dict(
        {"date": dates, "value": value.tolist()},
        time_column="date",
    )

def main() -> None:
    series = _generate_daily_series(n_days=365 * 3, seed=42)
    test_horizon = 73
    train_val = series.head(series.data.height - test_horizon)
    test = series.tail(test_horizon)
    actual = test.data["value"].to_numpy()
    print(f"Split: train_val={train_val.data.height} days, test={test_horizon} days\n")

    backtest_horizon = 30
    forecasters: dict[str, BaseTimeSeriesForecaster] = {
        "seasonal_naive": SeasonalNaiveForecaster(
            target_column="value",
            prediction_length=backtest_horizon,
            season_length=7,
        ),
        "auto_ets": AutoEtsForecaster(
            target_column="value",
            prediction_length=backtest_horizon,
            season_length=7,
        ),
        "auto_arima": AutoArimaForecaster(
            target_column="value",
            prediction_length=backtest_horizon,
            season_length=7,
        ),
        "auto_theta": AutoThetaForecaster(
            target_column="value",
            prediction_length=backtest_horizon,
            season_length=7,
        ),
        "mstl": MstlForecaster(
            target_column="value",
            prediction_length=backtest_horizon,
            season_lengths=[7, 365],
        ),
        "prophet": ProphetForecaster(
            target_column="value",
            prediction_length=backtest_horizon,
        ),
        "chronos_2": Chronos2(
            target_column="value",
            prediction_length=backtest_horizon,
            context_length=None,
        ),
    }

    rows: dict[str, dict[str, float]] = {}
    for name, model in forecasters.items():
        print(
            f"Evaluating {name} "
            f"(5-fold rolling-origin backtest, h={backtest_horizon})..."
        )
        bt = model.backtest(train_val, n_splits=5)
        forecast = model.forecast(train_val, prediction_length=test_horizon).data
        predicted = forecast["q_0.5"].to_numpy()
        err = predicted - actual
        test_mae = float(np.mean(np.abs(err)))
        test_rmse = math.sqrt(float(np.mean(err**2)))
        rows[name] = {
            "bt_mae": bt.average,
            "bt_rmse": bt.average_rmse,
            "test_mae": test_mae,
            "test_rmse": test_rmse,
        }

    results_df = pd.DataFrame.from_dict(rows, orient="index").sort_values("bt_mae")
    results_df.index.name = "model"
    print(f"\nMulti-step forecasting comparison (test horizon={test_horizon} days):")
    print(results_df.to_string(float_format=lambda v: f"{v:.3f}"))

if __name__ == "__main__":
    main()
