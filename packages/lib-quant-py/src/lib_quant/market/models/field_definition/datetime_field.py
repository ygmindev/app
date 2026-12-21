from datetime import datetime
from typing import Any, ClassVar

from lib_quant.market.models.field_definition.field_definition import FieldDefinition


class DateTimeField(FieldDefinition):
    type_label: ClassVar[str] = "datetime"

    def parse(self, raw_val: Any) -> datetime | None:
        if isinstance(raw_val, datetime):
            return raw_val
        if raw_val is None:
            return None
        try:
            return datetime.fromisoformat(str(raw_val).strip())
        except ValueError:
            return None
