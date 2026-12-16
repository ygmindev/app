import numpy as np
from lib_shared.core.constants import DataType
from lib_shared.core.utils.invalid_type_exception import InvalidTypeException


def _get_numpy_type(
    params: DataType | None,
) -> type[np.generic] | None:
    if params is None:
        return None
    match params:
        case DataType.FLOAT | DataType.FLOAT32:
            return np.float32
        case DataType.FLOAT64:
            return np.float64
        case DataType.INT | DataType.INT32:
            return np.int32
        case DataType.INT64 | DataType.LONG:
            return np.int64
        case DataType.BOOL:
            return np.bool_
        case DataType.STRING:
            return np.str_
        case _:
            raise InvalidTypeException()


get_numpy_type = _get_numpy_type
