from lib_quant.market.models.field_definition.constants import NumberUnit
from lib_quant.market.models.field_definition.number_field import NumberField
from lib_shared.core.utils.field.field import Field


class RateField(NumberField):
    """Interest rate stored as a decimal fraction; `AUTO` unit reads `%`/`bps` per value."""

    unit: NumberUnit = Field(default=NumberUnit.AUTO)
    min_value: float | None = Field(default=-0.02)
    max_value: float | None = Field(default=0.25)
