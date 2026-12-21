"""Visualize time series forecast: historical + predicted + actual overlay.

Generates a synthetic daily series, splits chronologically into history (80%)
and held-out future (20%), forecasts with `Chronos2`, and opens a matplotlib
plot showing historical data, median forecast + 80% interval, and actuals.

Run:
    run rp --app=lib_ai --patterns="examples/visualize_forecast.py"
"""

from __future__ import annotations

from datetime import date, timedelta
from pathlib import Path

import numpy as np

from lib_ai.data.time_series_data import TimeSeriesData
from lib_ai.model.foundation.time_series.chronos_2 import Chronos2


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
    return TimeSeriesData.from_time_dict(
        {"date": dates, "value": value.tolist()},
        time_column="date",
    )


def main() -> None:
    series = _generate_daily_series(n_days=365 * 3, seed=42)
    test_horizon = 73
    history = series.head(series.data.height - test_horizon)
    actual = series.tail(test_horizon)

    model = Chronos2(
        target_column="value",
        prediction_length=test_horizon,
        context_length=None,
    )

    out_path = Path("/tmp/chronos_2_forecast.png")
    model.visualize(
        context=history,
        actual=actual,
        title="Chronos-2 Forecast vs Actual",
        save_path=out_path,
        show=True,
    )
    print(f"Saved plot to {out_path}")


if __name__ == "__main__":
    main()
