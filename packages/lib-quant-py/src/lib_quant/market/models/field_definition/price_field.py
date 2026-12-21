from typing import Any

from lib_quant.market.models.field_definition.number_field import NumberField
from lib_quant.market.utils.financial_parser.financial_parser import FinancialParser


class PriceField(NumberField):
    """Bond price quoted in decimals or 32nds (`99-16+`); `unit` does not apply."""

    def parse(self, raw_val: Any) -> float | None:
        val = FinancialParser.parse_price(raw_val)
        return None if val is None else val * self.scale
