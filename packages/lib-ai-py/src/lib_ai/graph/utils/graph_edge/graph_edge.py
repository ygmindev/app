# template version: 1.0.0

from collections.abc import Callable

from lib_shared.core.utils.base_model.base_model import BaseModel
from lib_shared.core.utils.field.field import Field

from lib_ai.graph.constants import GraphNodeType


class GraphEdge[TState: BaseModel](BaseModel):
    """`end` may be a router returning a node name (or `mapping` key) for conditional edges."""

    end: GraphNodeType | str | Callable[[TState], str] = Field()
    mapping: dict[str, GraphNodeType | str] | None = Field(default=None)
    start: GraphNodeType | str = Field()
