from typing import Any

from lib_quant.market.models.data_spec.base_data_spec import BaseDataSpec
from lib_quant.market.utils.financial_parser.financial_parser import FinancialParser
from lib_shared.core.utils.is_listlike.is_listlike import is_listlike
from pydantic import field_validator


class TenorDataSpec(BaseDataSpec):
    """`BaseDataSpec` keyed by tenor labels (`"3M"`, `"10Y"`); `target_keys` accepts `Period`s."""

    @field_validator("target_keys", mode="before")
    @classmethod
    def _coerce_tenor_keys(cls, value: Any) -> Any:
        if is_listlike(value):
            return [FinancialParser.as_tenor_label(item) for item in value]
        return value

    def normalize_key(self, raw_key: Any) -> str | None:
        return FinancialParser.parse_tenor(raw_key)
