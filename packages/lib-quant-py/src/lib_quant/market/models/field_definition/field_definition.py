from typing import Any, ClassVar

from lib_shared.core.utils.base_model.base_model import BaseModel
from lib_shared.core.utils.field.field import Field


class FieldDefinition(BaseModel):
    """
    Schema, extraction, and validation metadata for a single field.

    The subclass is the field's type: it declares how raw values are parsed (`parse`) and
    the type name shown to an LLM (`type_label`). `choices` optionally restricts the
    allowed values of any field type.
    """

    type_label: ClassVar[str] = "str"

    name: str
    description: str = Field(default="")
    synonyms: tuple[str, ...] = Field(default=())
    required: bool = Field(default=False)
    choices: tuple[str, ...] = Field(default=())

    @property
    def schema_type(self) -> str:
        """Type text for LLM extraction prompts: the allowed choices, else `type_label`."""
        if self.choices:
            return " | ".join(repr(c) for c in self.choices)
        return self.type_label

    def parse(self, raw_val: Any) -> Any:
        if raw_val is None:
            return None
        text = str(raw_val).strip()
        return text or None
