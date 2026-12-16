from pathlib import Path

import numpy as np
import pytest
import torch
from lib_shared.core.constants import DataType

from lib_ai.data.matrix_data import MatrixData
from lib_ai.data.matrix_data.constants import MatrixDataType
from lib_ai.data.matrix_data.matrix_data_fixtures import (
    MATRIX_DATA_FIXTURE_1,
    MATRIX_DATA_FIXTURE_2,
)

def test_concat() -> None:
    result = MATRIX_DATA_FIXTURE_1.concat(MATRIX_DATA_FIXTURE_2)
    assert torch.eq(
        result.to_tensor(),
        torch.tensor(
            [
                [0, 1, 2],
                [3, 4, 5],
                [6, 7, 8],
                [9, 10, 11],
                [12, 13, 14],
                [15, 16, 17],
                [18, 19, 20],
                [21, 22, 23],
                [24, 25, 26],
                [27, 28, 29],
            ]
        ),
    ).all()

def test_index() -> None:
    result = MATRIX_DATA_FIXTURE_1[1]
    assert result.shape == (1, 3)
    assert torch.equal(result.to_tensor(), torch.tensor([[3, 4, 5]]))

    result_neg = MATRIX_DATA_FIXTURE_1[-1]
    assert result_neg.shape == (1, 3)
    assert torch.equal(result_neg.to_tensor(), torch.tensor([[12, 13, 14]]))

    with pytest.raises(IndexError):
        _ = MATRIX_DATA_FIXTURE_1[99]

    result = MATRIX_DATA_FIXTURE_1[[1, 3]]
    assert torch.equal(
        result.to_tensor(),
        torch.tensor([[3, 4, 5], [9, 10, 11]]),
    )

    result_tuple = MATRIX_DATA_FIXTURE_1[(1, 3)]
    assert torch.equal(
        result_tuple.to_tensor(),
        torch.tensor([[3, 4, 5], [9, 10, 11]]),
    )

    result = MATRIX_DATA_FIXTURE_1[1:3]
    assert torch.equal(
        result.to_tensor(),
        torch.tensor([[3, 4, 5], [6, 7, 8]]),
    )

    mask = [True, False, True, False, False]
    assert torch.equal(
        MATRIX_DATA_FIXTURE_1[mask].to_tensor(),
        torch.tensor([[0, 1, 2], [6, 7, 8]]),
    )

def test_split() -> None:
    train, test = MATRIX_DATA_FIXTURE_1.split(size=0.8)
    assert torch.equal(
        train.to_tensor(),
        torch.tensor(
            [
                [0, 1, 2],
                [3, 4, 5],
                [6, 7, 8],
                [9, 10, 11],
            ]
        ),
    )
    assert torch.equal(test.to_tensor(), torch.tensor([[12, 13, 14]]))

def test_head_tail_shuffle_sample() -> None:
    assert MATRIX_DATA_FIXTURE_1.head(2) == MatrixData.from_array(
        [[0, 1, 2], [3, 4, 5]]
    )
    assert MATRIX_DATA_FIXTURE_1.tail(2) == MatrixData.from_array(
        [[9, 10, 11], [12, 13, 14]]
    )
    assert MATRIX_DATA_FIXTURE_1.tail(0).is_empty

    shuffled = MATRIX_DATA_FIXTURE_1.shuffle(random_seed=42)
    assert shuffled.shape == MATRIX_DATA_FIXTURE_1.shape

    sampled = MATRIX_DATA_FIXTURE_1.sample(n=3, random_seed=42)
    assert sampled.shape == (3, 3)

def test_from_array_numpy_and_conversions() -> None:
    vec = MatrixData.from_array([1, 2, 3], to=MatrixDataType.NUMPY)
    assert vec.shape == (3,)
    assert isinstance(vec.data, np.ndarray)
    assert not isinstance(vec.data, np.matrix)
    assert vec.to_numpy().dtype == np.int64
    assert vec.to_numpy(dtype=DataType.FLOAT).dtype == np.float32
    assert vec.to_tensor(dtype=DataType.FLOAT64).dtype == torch.float64

    grad_t = MatrixData(data=torch.tensor([1.0, 2.0], requires_grad=True))
    np.testing.assert_array_equal(
        grad_t.to_numpy(), np.array([1.0, 2.0], dtype=np.float32)
    )

def test_equals_and_has_nan() -> None:
    a = MatrixData.from_array([2**24])
    b = MatrixData.from_array([2**24 + 1])
    assert a != b
    assert not a.equals(b)

    assert MATRIX_DATA_FIXTURE_1 == MATRIX_DATA_FIXTURE_1
    assert not MATRIX_DATA_FIXTURE_1.has_nan
    assert MatrixData.from_array([1.0, float("nan")]).has_nan

def test_save_and_load(tmp_path: Path) -> None:
    pt_path = tmp_path / "m.pt"
    MATRIX_DATA_FIXTURE_1.save(pt_path)
    assert MatrixData.load(pt_path) == MATRIX_DATA_FIXTURE_1

    npy_path = tmp_path / "m.npy"
    MATRIX_DATA_FIXTURE_1.save(npy_path)
    loaded_np = MatrixData.load(npy_path)
    assert loaded_np.data_type == MatrixDataType.NUMPY
    np.testing.assert_array_equal(
        loaded_np.to_numpy(), MATRIX_DATA_FIXTURE_1.to_numpy()
    )

def test_shape() -> None:
    assert MATRIX_DATA_FIXTURE_1.shape == (5, 3)
