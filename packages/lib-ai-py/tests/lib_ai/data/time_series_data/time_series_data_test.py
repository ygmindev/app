from datetime import date

import pytest
import torch

from lib_ai.data.table_data import TableData
from lib_ai.data.time_series_data import TimeSeriesData
from lib_ai.data.time_series_data.time_series_data_fixtures import (
    TIME_SERIES_DATA_FIXTURE_1,
    TIME_SERIES_DATA_FIXTURE_2,
)

def test_validation_and_sorting() -> None:
    unsorted = TimeSeriesData.from_dict(
        {
            "date": [date(2025, 1, 3), date(2025, 1, 1), date(2025, 1, 2)],
            "price": [30.0, 10.0, 20.0],
        },
        time_column="date",
    )
    assert unsorted.start_time == date(2025, 1, 1)
    assert unsorted.end_time == date(2025, 1, 3)
    assert unsorted[0, "price"] == 10.0
    assert unsorted.value_columns == ["price"]

    with pytest.raises(ValueError, match="time_column"):
        TimeSeriesData.from_dict({"x": [1, 2]}, time_column="date")

def test_inherited_operations_preserve_metadata() -> None:
    head = TIME_SERIES_DATA_FIXTURE_1.head(2)
    assert isinstance(head, TimeSeriesData)
    assert head.time_column == "date"
    assert len(head) == 2

    combined = TIME_SERIES_DATA_FIXTURE_2.concat(TIME_SERIES_DATA_FIXTURE_1)
    assert isinstance(combined, TimeSeriesData)
    assert len(combined) == 8
    assert combined.start_time == date(2025, 1, 1)
    assert combined.end_time == date(2025, 1, 8)

    with pytest.raises(ValueError, match="protected"):
        TIME_SERIES_DATA_FIXTURE_1.drop_columns(["date"])

    vals_only = TIME_SERIES_DATA_FIXTURE_1[["price"]]
    assert type(vals_only) is TableData

def test_split_and_split_by_time() -> None:
    train, test = TIME_SERIES_DATA_FIXTURE_1.split(size=0.8)
    assert isinstance(train, TimeSeriesData)
    assert isinstance(test, TimeSeriesData)
    assert len(train) == 4
    assert len(test) == 1
    assert train.end_time < test.start_time

    with pytest.raises(ValueError, match="shuffle"):
        TIME_SERIES_DATA_FIXTURE_1.split(size=0.8, is_shuffle=True)

    with pytest.raises(ValueError, match="shuffle"):
        TIME_SERIES_DATA_FIXTURE_1.shuffle()

    t_train, t_test = TIME_SERIES_DATA_FIXTURE_1.split_by_time(date(2025, 1, 3))
    assert len(t_train) == 3
    assert len(t_test) == 2
    assert t_train.end_time == date(2025, 1, 3)
    assert t_test.start_time == date(2025, 1, 4)

def test_between_lag_diff_rolling_fill_resample() -> None:
    windowed = TIME_SERIES_DATA_FIXTURE_1.between(
        start=date(2025, 1, 2), end=date(2025, 1, 4)
    )
    assert len(windowed) == 3

    lagged = TIME_SERIES_DATA_FIXTURE_1.lag(periods=[1, 2], columns=["price"])
    assert "price_lag_1" in lagged.columns
    assert "price_lag_2" in lagged.columns
    assert lagged[1, "price_lag_1"] == 100.0

    diffed = TIME_SERIES_DATA_FIXTURE_1.diff(periods=1, columns=["price"])
    assert diffed[1, "price_diff_1"] == 2.0

    pct = TIME_SERIES_DATA_FIXTURE_1.pct_change(periods=1, columns=["price"])
    assert pytest.approx(pct[1, "price_pct_1"]) == 0.02

    rolled = TIME_SERIES_DATA_FIXTURE_1.rolling(
        window_size=2, agg="mean", columns=["price"]
    )
    assert rolled[1, "price_roll_mean_2"] == 101.0

    with_null = TimeSeriesData.from_dict(
        {
            "date": [date(2025, 1, 1), date(2025, 1, 2), date(2025, 1, 3)],
            "price": [10.0, None, 30.0],
        },
        time_column="date",
    )
    assert with_null.fill_missing("forward")[1, "price"] == 10.0
    assert with_null.fill_missing("interpolate")[1, "price"] == 20.0

    resampled = TIME_SERIES_DATA_FIXTURE_1.resample(every="2d", agg="mean")
    assert len(resampled) == 3

def test_to_matrix_and_to_windows() -> None:
    mat = TIME_SERIES_DATA_FIXTURE_1.to_matrix()
    assert mat.shape == (5, 2)
    assert mat.dtype == torch.float32

    x, y = TIME_SERIES_DATA_FIXTURE_1.to_windows(
        window_size=2,
        horizon=1,
        feature_columns=["price", "volume"],
        target_columns=["price"],
    )
    assert x.shape == (3, 2, 2)
    assert y.shape == (3, 1, 1)
    assert torch.equal(
        x[0].to_tensor(),
        torch.tensor([[[100.0, 10.0], [102.0, 20.0]]]),
    )
    assert torch.equal(y[0].to_tensor(), torch.tensor([[[101.0]]]))

def test_panel_time_series() -> None:
    panel = TimeSeriesData.from_dict(
        {
            "symbol": ["AAPL", "AAPL", "AAPL", "AAPL", "MSFT", "MSFT", "MSFT", "MSFT"],
            "date": [
                date(2025, 1, 1),
                date(2025, 1, 2),
                date(2025, 1, 3),
                date(2025, 1, 4),
                date(2025, 1, 1),
                date(2025, 1, 2),
                date(2025, 1, 3),
                date(2025, 1, 4),
            ],
            "price": [10.0, 11.0, 12.0, 13.0, 20.0, 22.0, 24.0, 26.0],
        },
        time_column="date",
        group_columns=("symbol",),
    )

    train, test = panel.split(size=0.75)
    assert train.end_time == date(2025, 1, 3)
    assert test.start_time == date(2025, 1, 4)
    assert len(train) == 6
    assert len(test) == 2

    lagged = panel.lag(periods=1, columns=["price"])
    assert lagged[4, "price_lag_1"] is None

    x, y = panel.to_windows(window_size=2, horizon=1)
    assert x.shape == (4, 2, 1)
    assert y.shape == (4, 1, 1)
