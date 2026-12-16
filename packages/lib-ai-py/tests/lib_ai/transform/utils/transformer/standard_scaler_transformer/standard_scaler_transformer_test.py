import numpy as np
from lib_shared.core.constants import DataType

from lib_ai.data.matrix_data import MatrixData
from lib_ai.data.table_data import TableData
from lib_ai.transform.utils.transformer.standard_scaler_transformer import (
    StandardScalerTransformer,
)


def test_works() -> None:
    raw = TableData.from_dict({"a": [0, 0, 1, 1], "b": [1, 1, 0, 0]})
    arr = raw.to_numpy()
    expected = MatrixData.from_array(
        (arr - np.mean(arr, axis=0)) / np.std(arr, axis=0, ddof=1)
    )
    out = StandardScalerTransformer().fit_transform(data=raw)
    assert out.to_matrix(dtype=DataType.FLOAT64).equals(expected)
