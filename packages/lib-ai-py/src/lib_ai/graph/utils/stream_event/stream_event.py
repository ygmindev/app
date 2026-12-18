# template version: 1.0.0

import json
from typing import Annotated, Any, Self

from annotated_types import Interval
from lib_shared.core.utils.base_model.base_model import BaseModel
from lib_shared.core.utils.field.field import Field
from pydantic import ValidationError

from .constants import StreamEventType, StreamPhase


class StreamEvent(BaseModel):
    data: dict[str, Any] | None = Field(default=None)
    message: str | None = Field(default=None)
    node: str | None = Field(default=None)
    phase: StreamPhase | None = Field(default=None)
    progress: Annotated[float, Interval(ge=0.0, le=1.0)] | None = Field(default=None)
    type: StreamEventType = Field(default=StreamEventType.STATUS)

    def to_sse(self) -> str:
        fields = self.model_dump(mode="json", exclude={"type"}, exclude_none=True)
        if isinstance(nested := fields.pop("data", None), dict):
            fields.update(nested)
        return f"event: {self.type}\ndata: {json.dumps(fields)}\n\n"

    @classmethod
    def from_chunk(cls, data: Any) -> Self | None:
        if isinstance(data, cls):
            return data
        if not isinstance(data, dict) or data.get("type") not in StreamEventType:
            return None
        try:
            return cls.model_validate(data)
        except ValidationError:
            return None


def done_sse() -> str:
    return "event: done\ndata: {}\n\n"
