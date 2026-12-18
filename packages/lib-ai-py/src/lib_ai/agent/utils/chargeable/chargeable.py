# template version: 1.0.0

from lib_ai.agent.utils.closeable.closeable import child_nodes


class Chargeable:
    """Token and cost usage, summed over the chargeable leaves under `nodes` / `node`.

    Leaves (e.g. `LlmChargeable`) override the usage properties and `reset`.
    """

    @property
    def chargeable_nodes(self) -> list["Chargeable"]:
        leaves: list[Chargeable] = []
        for child in child_nodes(self):
            if isinstance(child, Chargeable):
                leaves.extend(child.chargeable_nodes or [child])
        return leaves

    @property
    def input_tokens(self) -> int:
        return sum(node.input_tokens for node in self.chargeable_nodes)

    @property
    def output_tokens(self) -> int:
        return sum(node.output_tokens for node in self.chargeable_nodes)

    @property
    def total_tokens(self) -> int:
        return self.input_tokens + self.output_tokens

    @property
    def cost(self) -> float | None:
        """None when any leaf's cost is unknown."""
        total = 0.0
        for node in self.chargeable_nodes:
            if (cost := node.cost) is None:
                return None
            total += cost
        return total

    def reset(self) -> None:
        for node in self.chargeable_nodes:
            node.reset()
