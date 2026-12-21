from typing import Any, ClassVar

from lib_quant.market.models.field_definition.constants import NumberUnit
from lib_quant.market.models.field_definition.field_definition import FieldDefinition
from lib_quant.market.utils.financial_parser.financial_parser import FinancialParser
from lib_shared.core.utils.field.field import Field

_UNIT_FACTOR: dict[NumberUnit, float] = {
    NumberUnit.RAW: 1.0,
    NumberUnit.PERCENT: 0.01,
    NumberUnit.BPS: 0.0001,
}


class NumberField(FieldDefinition):
    """
    Numeric field. Parsed values are canonical: `unit` converts a quoted percent/bps
    figure to a decimal fraction, `scale` converts e.g. millions to raw units, and
    `min_value` / `max_value` (in canonical units, either optional) reject implausible values.

    `unit=AUTO` reads each value's own `%` / `bps` suffix, assuming percent for large
    unlabeled numbers, for sources that quote the same field differently.
    """

    type_label: ClassVar[str] = "number"

    unit: NumberUnit = Field(default=NumberUnit.RAW)
    scale: float = Field(default=1.0)
    min_value: float | None = Field(default=None)
    max_value: float | None = Field(default=None)

    def is_out_of_range(self, value: float) -> bool:
        if self.min_value is not None and value < self.min_value:
            return True
        return self.max_value is not None and value > self.max_value

    def parse(self, raw_val: Any) -> float | None:
        if self.unit == NumberUnit.AUTO:
            val = FinancialParser.parse_rate(raw_val)
            return None if val is None else val * self.scale
        val = FinancialParser.parse_float(raw_val)
        if val is None:
            return None
        return round(val * self.scale * _UNIT_FACTOR[self.unit], 10)
