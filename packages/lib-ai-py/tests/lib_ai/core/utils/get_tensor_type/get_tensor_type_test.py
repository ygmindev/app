import pytest
import torch
from lib_shared.core.constants import DataType
from lib_shared.core.utils.invalid_type_exception import InvalidTypeException

from lib_ai.core.utils.get_tensor_type import get_tensor_type


def test_get_tensor_type() -> None:
    assert get_tensor_type(None) is None
    assert get_tensor_type(DataType.FLOAT) is torch.float32
    assert get_tensor_type(DataType.FLOAT32) is torch.float32
    assert get_tensor_type(DataType.FLOAT64) is torch.float64
    assert get_tensor_type(DataType.INT) is torch.int32
    assert get_tensor_type(DataType.INT32) is torch.int32
    assert get_tensor_type(DataType.INT64) is torch.int64
    assert get_tensor_type(DataType.LONG) is torch.int64
    assert get_tensor_type(DataType.BOOL) is torch.bool
    with pytest.raises(InvalidTypeException):
        get_tensor_type(DataType.STRING)
