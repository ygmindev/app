from typing import Any


def _is_listlike(
    params: Any,
) -> bool:
    # Array-likes (e.g. numpy arrays) expose __array__; checked duck-typed to avoid a numpy import.
    return isinstance(params, (list, tuple)) or hasattr(params, "__array__")


is_listlike = _is_listlike
