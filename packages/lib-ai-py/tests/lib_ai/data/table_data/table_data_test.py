from pathlib import Path

import numpy as np
import polars as pl
import pytest
import torch
from lib_shared.core.constants import DataType

from lib_ai.data.matrix_data import MatrixData
from lib_ai.data.table_data import TableData
from lib_ai.data.table_data.table_data_fixtures import (
    TABULAR_DATA_FIXTURE_1,
    TABULAR_DATA_FIXTURE_2,
)


def test_concat_head_tail() -> None:
    result = TABULAR_DATA_FIXTURE_1.concat(TABULAR_DATA_FIXTURE_2)
    assert np.array_equal(
        result.to_numpy(),
        np.array(
            [
                [0, "a"],
                [1, "b"],
                [2, "c"],
                [3, "d"],
                [4, "e"],
                [5, "f"],
                [6, "g"],
                [7, "h"],
                [8, "i"],
                [9, "j"],
            ],
            dtype=object,
        ),
    )

    assert np.array_equal(
        result.head(3).to_numpy(),
        np.array([[0, "a"], [1, "b"], [2, "c"]], dtype=object),
    )
    assert np.array_equal(
        result.tail(2).to_numpy(),
        np.array([[8, "i"], [9, "j"]], dtype=object),
    )


def test_index() -> None:
    assert np.array_equal(
        TABULAR_DATA_FIXTURE_1[1].to_numpy(),
        np.array([[1, "b"]], dtype=object),
    )
    assert np.array_equal(
        TABULAR_DATA_FIXTURE_1[-1].to_numpy(),
        np.array([[4, "e"]], dtype=object),
    )
    with pytest.raises(IndexError):
        _ = TABULAR_DATA_FIXTURE_1[99]

    assert np.array_equal(
        TABULAR_DATA_FIXTURE_1[[1, 2, 3]].to_numpy(),
        np.array([[1, "b"], [2, "c"], [3, "d"]], dtype=object),
    )
    assert np.array_equal(
        TABULAR_DATA_FIXTURE_1[1:4].to_numpy(),
        np.array([[1, "b"], [2, "c"], [3, "d"]], dtype=object),
    )

    col = TABULAR_DATA_FIXTURE_1["int"]
    assert isinstance(col, MatrixData)
    np.testing.assert_array_equal(col.to_numpy(), np.array([0, 1, 2, 3, 4]))

    subset = TABULAR_DATA_FIXTURE_1[["int"]]
    assert subset.columns == ["int"]
    assert subset.shape == (5, 1)

    assert TABULAR_DATA_FIXTURE_1[1, "str"] == "b"

    masked = TABULAR_DATA_FIXTURE_1[[True, False, True, False, False]]
    assert masked.shape == (2, 2)
    assert masked[1, "str"] == "c"


def test_split() -> None:
    train, test = TABULAR_DATA_FIXTURE_1.split(size=0.8)
    assert np.array_equal(
        train.to_numpy(),
        np.array([[0, "a"], [1, "b"], [2, "c"], [3, "d"]], dtype=object),
    )
    assert np.array_equal(
        test.to_numpy(),
        np.array([[4, "e"]], dtype=object),
    )


def test_map_filter_with_column() -> None:
    result = TABULAR_DATA_FIXTURE_1.map(
        column="float",
        func=lambda x: float(x["int"]),
        columns=["int"],
        return_dtype=pl.Float64,
    )
    assert np.array_equal(
        result.to_numpy(),
        np.array(
            [
                [0, "a", 0.0],
                [1, "b", 1.0],
                [2, "c", 2.0],
                [3, "d", 3.0],
                [4, "e", 4.0],
            ],
            dtype=object,
        ),
    )

    expr_res = TABULAR_DATA_FIXTURE_1.with_column("doubled", pl.col("int") * 2)
    assert expr_res[2, "doubled"] == 4

    filtered = TABULAR_DATA_FIXTURE_1.filter(pl.col("int") >= 3)
    assert len(filtered) == 2


def test_to_matrix_and_from_matrix() -> None:
    with pytest.raises(TypeError):
        TABULAR_DATA_FIXTURE_1.to_matrix()

    mat = TABULAR_DATA_FIXTURE_1.to_matrix(columns=["int"], dtype=DataType.FLOAT)
    assert mat.shape == (5, 1)
    assert mat.dtype == torch.float32

    rebuilt = TableData.from_matrix(mat, columns=["int"])
    assert rebuilt.columns == ["int"]
    assert rebuilt.shape == (5, 1)


def test_to_numpy_dtype() -> None:
    numeric = TableData.from_dict({"a": [1, 2], "b": [3, 4]})
    assert numeric.to_numpy(dtype=DataType.FLOAT32).dtype == np.float32
    assert numeric.to_numpy(dtype=DataType.FLOAT64).dtype == np.float64


def test_parquet_and_csv_roundtrip(tmp_path: Path) -> None:
    pq_path = tmp_path / "t.parquet"
    TABULAR_DATA_FIXTURE_1.to_parquet(pq_path)
    assert TableData.from_parquet(pq_path) == TABULAR_DATA_FIXTURE_1

    csv_path = tmp_path / "t.csv"
    TABULAR_DATA_FIXTURE_1.to_csv(csv_path)
    assert TableData.from_csv(csv_path) == TABULAR_DATA_FIXTURE_1


def test_shape_and_nulls() -> None:
    assert TABULAR_DATA_FIXTURE_1.shape == (5, 2)
    assert not TABULAR_DATA_FIXTURE_1.has_nulls
    with_nulls = TableData.from_dict({"a": [1, None, 3]})
    assert with_nulls.has_nulls
    assert len(with_nulls.drop_na()) == 2
