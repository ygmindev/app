from datetime import date

from lib_ai.data.time_series_data import TimeSeriesData

TIME_SERIES_DATA_FIXTURE_1 = TimeSeriesData.from_time_dict(
    {
        "date": [
            date(2025, 1, 1),
            date(2025, 1, 2),
            date(2025, 1, 3),
            date(2025, 1, 4),
            date(2025, 1, 5),
        ],
        "price": [100.0, 102.0, 101.0, 105.0, 110.0],
        "volume": [10, 20, 15, 25, 30],
    },
    time_column="date",
)

TIME_SERIES_DATA_FIXTURE_2 = TimeSeriesData.from_time_dict(
    {
        "date": [
            date(2025, 1, 6),
            date(2025, 1, 7),
            date(2025, 1, 8),
        ],
        "price": [112.0, 115.0, 114.0],
        "volume": [35, 40, 38],
    },
    time_column="date",
)
