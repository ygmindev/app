from typing import Any

from lib_quant.market.constants import (
    DEFAULT_SOFR_KEYS,
    MarketDomain,
    SofrRateType,
)
from lib_quant.market.models.data_spec.base_data_spec import BaseDataSpec
from lib_quant.market.models.field_definition import (
    FieldDefinition,
    KeyField,
    RateField,
)
from lib_quant.market.utils.financial_parser.financial_parser import FinancialParser
from lib_shared.core.utils.field.field import Field

_DEFAULT_SOFR_FIELDS: tuple[FieldDefinition, ...] = (
    KeyField(
        name="rate_type",
        choices=tuple(m.value for m in SofrRateType),
        synonyms=("type", "benchmark", "name", "description", "rate_name", "record_key"),
    ),
    RateField(
        name="rate",
        required=True,
        description="rate as shown (e.g. '3.91%')",
        synonyms=("percentrate", "percent_rate", "value", "sofr", "yield", "last"),
    ),
)


class SofrMarketSpec(BaseDataSpec):
    """
    Domain specification & deterministic validator for SOFR rates, compounded averages
    and Term SOFR benchmarks.
    """

    domain: str = Field(default=MarketDomain.SOFR)
    description: str = Field(default="SOFR benchmark rates")
    fields: tuple[FieldDefinition, ...] = Field(default=_DEFAULT_SOFR_FIELDS)
    target_keys: list[str] = Field(default_factory=lambda: list(DEFAULT_SOFR_KEYS))
    discrepancy_tolerance: float = Field(default=0.0002)
    as_of_tolerance_days: int = Field(default=1)

    @property
    def signal_keywords(self) -> tuple[str, ...]:
        return (
            "sofr",
            "secured overnight",
            "average30day",
            "average90day",
            "average180day",
            "percentrate",
            "effectivedate",
            "term sofr",
        )

    def normalize_key(self, raw_key: Any) -> str | None:
        parsed = FinancialParser.parse_sofr_rate_type(raw_key)
        return parsed.value if parsed is not None else None
