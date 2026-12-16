from __future__ import annotations

from typing import Any

import pandas as pd
import polars as pl
import torch
from lib_shared.core.utils.private_field.private_field import PrivateField

from lib_ai.data.table_data import TableData
from lib_ai.data.time_series_data import TimeSeriesData
from lib_ai.model.foundation.time_series.base_time_series_foundation import (
    BaseTimeSeriesFoundation,
    quantile_column,
)

CHRONOS_2_CHECKPOINT = "amazon/chronos-2"
SERIES_ID_COLUMN = "series_id"
_INTERNAL_ID_COLUMN = "__chronos_id"


class Chronos2(BaseTimeSeriesFoundation):
    """
    Amazon Chronos-2 zero-shot forecaster (`chronos-forecasting` >= 3.0).

    The pretrained weights are used as-is: no fine-tuning and no per-series
    training. The model is loaded once at construction. Chronos-2 runs on CPU but
    is much faster on CUDA. Groups in the input become separate series, and the
    output carries a `series_id` column identifying each one.
    """

    checkpoint: str = CHRONOS_2_CHECKPOINT
    device: str | None = None
    batch_size: int = 256

    _pipeline: Any = PrivateField()

    def model_post_init(self, __context: Any) -> None:
        from chronos import Chronos2Pipeline

        device = self.device or ("cuda" if torch.cuda.is_available() else "cpu")
        self._pipeline = Chronos2Pipeline.from_pretrained(
            self.checkpoint,
            device_map=device,
        )

    def forecast(
        self,
        context: TimeSeriesData,
        prediction_length: int | None = None,
    ) -> TableData:
        horizon = prediction_length or self.prediction_length
        time_column = context.time_column

        if context.group_columns:
            series_id = pl.concat_str(
                [pl.col(c).cast(pl.Utf8) for c in context.group_columns],
                separator="|",
            )
        else:
            series_id = pl.lit("series")

        frame = context.data.select(
            series_id.alias(_INTERNAL_ID_COLUMN),
            pl.col(time_column),
            pl.col(self.target_column),
        ).to_pandas()
        frame[time_column] = pd.to_datetime(frame[time_column])

        predicted = self._pipeline.predict_df(
            frame,
            id_column=_INTERNAL_ID_COLUMN,
            timestamp_column=time_column,
            target=self.target_column,
            prediction_length=horizon,
            quantile_levels=self.quantile_levels,
            context_length=self.context_length,
            batch_size=self.batch_size,
        )

        result = pl.from_pandas(predicted).select(
            pl.col(_INTERNAL_ID_COLUMN).alias(SERIES_ID_COLUMN),
            pl.col(time_column),
            *[
                pl.col(str(level)).alias(quantile_column(level))
                for level in self.quantile_levels
            ],
        )
        return TableData(data=result)
