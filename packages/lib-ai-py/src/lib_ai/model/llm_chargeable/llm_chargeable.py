# template version: 1.0.0

from lib_shared.core.utils.base_model.base_model import BaseModel
from lib_shared.core.utils.field.field import Field

from lib_ai.agent.utils.chargeable.chargeable import Chargeable
from lib_ai.agent.utils.closeable.closeable import Closeable
from lib_ai.model.llm.llm import Llm
from lib_ai.model.structured_llm.structured_llm import StructuredLlm


class LlmChargeable(Chargeable, Closeable, BaseModel):
    """Chargeable leaf for graph nodes that call an LLM; reports the wrapped LLM's usage."""

    llm: Llm | StructuredLlm | None = Field(default=None)

    @property
    def input_tokens(self) -> int:
        return 0 if self.llm is None else self.llm.input_tokens

    @property
    def output_tokens(self) -> int:
        return 0 if self.llm is None else self.llm.output_tokens

    @property
    def cost(self) -> float | None:
        return 0.0 if self.llm is None else self.llm.cost

    def reset(self) -> None:
        if self.llm is not None:
            self.llm.reset()

    async def aclose(self) -> None:
        if self.llm is not None:
            await self.llm.aclose()
