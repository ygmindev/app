from typing import Any

from lib_quant.market.constants import (
    DEFAULT_SOFR_KEYS,
    MarketDomain,
    SofrRateType,
)
from lib_quant.market.models.dataset.dataset import Dataset
from lib_quant.market.models.dataset.tenor_dataset import TenorDataset
from lib_quant.market.models.field_definition import (
    FieldDefinition,
    KeyField,
    RateField,
)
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


class SofrDataset(Dataset):
    """
    Domain specification & deterministic validator for SOFR rates, compounded averages
    and Term SOFR benchmarks.
    """

    domain: str = Field(default=MarketDomain.SOFR)
    description: str = Field(default="SOFR benchmark rates")
    fields: tuple[FieldDefinition, ...] = Field(default=_DEFAULT_SOFR_FIELDS)
    target_keys: list[str] = Field(default_factory=lambda: list(DEFAULT_SOFR_KEYS))
    discrepancy_tolerance: float = Field(default=0.0002)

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

    def is_row_label(self, label: str) -> bool:
        """Tenors only: `normalize_key` also accepts titles such as "SOFR Swap Rates"."""
        return TenorDataset.parse_tenor(label) is not None

    def normalize_key(self, raw_key: Any) -> str | None:
        if raw_key is None:
            return None
        upper = str(raw_key).strip().upper()
        if not upper:
            return None
        for member in SofrRateType:
            if upper == member.value:
                return member.value
        if "INDEX" in upper:
            return None
        if "30" in upper and ("AVG" in upper or "AVERAGE" in upper or "DAY" in upper):
            return SofrRateType.AVG_30D.value
        if "90" in upper and ("AVG" in upper or "AVERAGE" in upper or "DAY" in upper):
            return SofrRateType.AVG_90D.value
        if "180" in upper and ("AVG" in upper or "AVERAGE" in upper or "DAY" in upper):
            return SofrRateType.AVG_180D.value
        if "TERM" in upper:
            if "1M" in upper or "1 MONTH" in upper or "1-MONTH" in upper:
                return SofrRateType.TERM_1M.value
            if "3M" in upper or "3 MONTH" in upper or "3-MONTH" in upper:
                return SofrRateType.TERM_3M.value
            if "6M" in upper or "6 MONTH" in upper or "6-MONTH" in upper:
                return SofrRateType.TERM_6M.value
            if "12M" in upper or "1Y" in upper or "12 MONTH" in upper:
                return SofrRateType.TERM_12M.value
        if upper in {"SOFR", "DAILY SOFR", "OVERNIGHT SOFR", "SECURED OVERNIGHT"}:
            return SofrRateType.OVERNIGHT.value
        if "SOFR" in upper and "AVG" not in upper and "TERM" not in upper:
            return SofrRateType.OVERNIGHT.value
        return None
