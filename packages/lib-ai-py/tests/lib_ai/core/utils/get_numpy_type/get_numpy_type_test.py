import numpy as np
from lib_shared.core.constants import DataType

from lib_ai.core.utils.get_numpy_type import get_numpy_type


def test_get_numpy_type() -> None:
    assert get_numpy_type(None) is None
    assert get_numpy_type(DataType.FLOAT) is np.float32
    assert get_numpy_type(DataType.FLOAT32) is np.float32
    assert get_numpy_type(DataType.FLOAT64) is np.float64
    assert get_numpy_type(DataType.INT) is np.int32
    assert get_numpy_type(DataType.INT32) is np.int32
    assert get_numpy_type(DataType.INT64) is np.int64
    assert get_numpy_type(DataType.LONG) is np.int64
    assert get_numpy_type(DataType.BOOL) is np.bool_
    assert get_numpy_type(DataType.STRING) is np.str_
