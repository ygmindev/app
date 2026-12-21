from typing import Callable, Protocol, cast, runtime_checkable

from lib_ai.data.matrix_data import MatrixData

Scorer = Callable[[MatrixData, MatrixData], float]


@runtime_checkable
class DecoratedScorer[TType: Scorer](Protocol):
    name: str
    is_loss: bool = False
    __call__: TType


def _scorable[TType: Scorer](
    name: str | None = None,
    is_loss: bool = False,
) -> Callable[[TType], DecoratedScorer[TType]]:

    def decorator(func: Scorer) -> DecoratedScorer:
        decorated = cast(DecoratedScorer[TType], func)
        decorated.name = name or getattr(func, "__name__", "")
        decorated.is_loss = is_loss
        return decorated

    return decorator


scorable = _scorable
