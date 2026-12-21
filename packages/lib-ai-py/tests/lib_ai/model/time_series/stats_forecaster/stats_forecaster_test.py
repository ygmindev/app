from datetime import date, timedelta

import numpy as np

from lib_ai.data.time_series_data import TimeSeriesData
from lib_ai.model.time_series.stats_forecaster import (
    AutoEtsForecaster,
    AutoThetaForecaster,
    MstlForecaster,
    SeasonalNaiveForecaster,
)


def _weekly_series(n_days: int = 84) -> TimeSeriesData:
    start = date(2025, 1, 1)
    dates = [start + timedelta(days=i) for i in range(n_days)]
    t = np.arange(n_days, dtype=np.float64)
    values = 10.0 + 0.1 * t + 2.0 * np.sin(2.0 * np.pi * t / 7.0)
    return TimeSeriesData.from_time_dict(
        {"date": dates, "value": values.tolist()},
        time_column="date",
    )


def test_stats_forecasters_return_expected_quantiles_and_backtest() -> None:
    series = _weekly_series(84)
    for cls in (
        SeasonalNaiveForecaster,
        AutoEtsForecaster,
        AutoThetaForecaster,
        MstlForecaster,
    ):
        model = cls(target_column="value", prediction_length=7, season_length=7)
        forecast = model.forecast(series)
        assert forecast.data.height == 7
        assert set(["q_0.1", "q_0.5", "q_0.9"]).issubset(forecast.data.columns)

        bt = model.backtest(series, n_splits=3)
        assert len(bt.mae) == 3
        assert len(bt.rmse) == 3
        assert bt.average >= 0.0


def test_visualize_saves_plot_with_actual_overlay(tmp_path) -> None:
    import matplotlib.pyplot as plt

    series = _weekly_series(84)
    context, actual = series.head(70), series.tail(14)
    model = AutoEtsForecaster(target_column="value", prediction_length=14)

    out_path = tmp_path / "forecast.png"
    fig = model.visualize(
        context=context,
        actual=actual,
        save_path=out_path,
        show=False,
    )
    plt.close(fig)

    assert out_path.exists()
    assert out_path.stat().st_size > 0
