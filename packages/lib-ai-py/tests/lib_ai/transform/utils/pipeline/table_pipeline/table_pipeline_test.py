import polars as pl

from lib_ai.data.table_data import TableData
from lib_ai.transform.utils.pipeline.table_pipeline.table_pipeline import TablePipeline
from lib_ai.transform.utils.transformer.min_max_scaler_transformer import MinMaxScalerTransformer


def test_fit_then_transform_scales_only_selected_columns() -> None:
    pipeline = TablePipeline(transformers=[(["a"], MinMaxScalerTransformer())])
    data = TableData(data=pl.DataFrame({"a": [0.0, 5.0, 10.0], "b": [1.0, 2.0, 3.0]}))

    pipeline.fit(data)
    result = pipeline.transform(data).to_dataframe()

    assert result["a"].to_list() == [0.0, 0.5, 1.0]
    assert result["b"].to_list() == [1.0, 2.0, 3.0]
