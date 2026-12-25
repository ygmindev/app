from datetime import date
from typing import Any, ClassVar

from lib_quant.datetime.utils.date_parser.date_parser import DateParser
from lib_quant.market.models.field_definition.field_definition import FieldDefinition


class DateField(FieldDefinition):
    type_label: ClassVar[str] = "date"

    def parse(self, raw_val: Any) -> date | None:
        return DateParser.parse_date(raw_val)
