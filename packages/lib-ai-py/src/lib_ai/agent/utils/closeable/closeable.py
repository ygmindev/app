# template version: 1.0.0

from typing import Any


def child_nodes(value: object) -> list[Any]:
    nodes = list(getattr(value, "nodes", None) or [])
    node = getattr(value, "node", None)
    return nodes if node is None else [*nodes, node]


class Closeable:
    async def aclose(self) -> None:
        for node in child_nodes(self):
            if isinstance(node, Closeable):
                await node.aclose()
