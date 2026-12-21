from datetime import date
from typing import Any, ClassVar

from lib_quant.market.models.field_definition.field_definition import FieldDefinition
from lib_quant.market.utils.financial_parser.financial_parser import FinancialParser


class DateField(FieldDefinition):
    type_label: ClassVar[str] = "date"

    def parse(self, raw_val: Any) -> date | None:
        return FinancialParser.parse_date(raw_val)
