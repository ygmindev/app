import torch
from lib_shared.core.constants import DataType
from lib_shared.core.utils.invalid_type_exception import InvalidTypeException


def _get_tensor_type(
    params: DataType | None,
) -> torch.dtype | None:
    if params is None:
        return None
    match params:
        case DataType.FLOAT | DataType.FLOAT32:
            return torch.float32
        case DataType.FLOAT64:
            return torch.float64
        case DataType.INT | DataType.INT32:
            return torch.int32
        case DataType.INT64 | DataType.LONG:
            return torch.int64
        case DataType.BOOL:
            return torch.bool
        case _:
            raise InvalidTypeException()


get_tensor_type = _get_tensor_type
