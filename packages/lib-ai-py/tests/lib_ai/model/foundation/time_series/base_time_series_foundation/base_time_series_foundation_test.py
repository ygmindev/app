import polars as pl
import pytest

from lib_ai.data.table_data import TableData
from lib_ai.data.time_series_data import TimeSeriesData
from lib_ai.model.foundation.time_series.base_time_series_foundation import (
    BaseTimeSeriesFoundation,
    quantile_column,
)

class _LastValueForecaster(BaseTimeSeriesFoundation):
    """Repeats the last observed value; quantiles are all equal to it."""

    def forecast(
        self,
        context: TimeSeriesData,
        prediction_length: int | None = None,
    ) -> TableData:
        horizon = prediction_length or self.prediction_length
        last_value = context.data[self.target_column][-1]
        last_time = context.data[context.time_column][-1]
        times = [last_time + i + 1 for i in range(horizon)]
        columns = {
            context.time_column: times,
            **{
                quantile_column(q): [last_value] * horizon for q in self.quantile_levels
            },
        }
        return TableData(data=pl.DataFrame(columns))

def _ramp(n_rows: int) -> TimeSeriesData:
    return TimeSeriesData.from_dict(
        {"t": list(range(n_rows)), "value": [float(i) for i in range(n_rows)]},
        time_column="t",
    )

def test_backtest_is_rolling_origin_and_time_ordered() -> None:
    model = _LastValueForecaster(target_column="value", prediction_length=5)

    result = model.backtest(_ramp(100), n_splits=3)

    assert result.mae == pytest.approx([3.0, 3.0, 3.0])
    assert result.average == pytest.approx(3.0)

def test_backtest_rejects_series_too_short_for_folds() -> None:
    model = _LastValueForecaster(target_column="value", prediction_length=5)

    with pytest.raises(ValueError, match="too short"):
        model.backtest(_ramp(10), n_splits=5)

def test_requires_median_quantile() -> None:
    with pytest.raises(ValueError, match="quantile_levels must include 0.5"):
        _LastValueForecaster(
            target_column="value",
            prediction_length=5,
            quantile_levels=[0.1, 0.9],
        )
