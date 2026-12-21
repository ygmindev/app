from typing import Any, ClassVar

from lib_quant.market.models.field_definition.number_field import NumberField


class IntegerField(NumberField):
    type_label: ClassVar[str] = "integer"

    def parse(self, raw_val: Any) -> int | None:
        val = super().parse(raw_val)
        if val is None or not float(val).is_integer():
            return None
        return int(val)
