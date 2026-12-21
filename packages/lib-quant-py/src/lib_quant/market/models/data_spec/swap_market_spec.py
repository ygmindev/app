import re
from typing import Any

from lib_quant.datetime.models.period.period import Period
from lib_quant.market.constants import DEFAULT_SWAP_TENORS, MarketDomain
from lib_quant.market.models.data_spec.tenor_data_spec import TenorDataSpec
from lib_quant.market.models.field_definition import (
    FieldDefinition,
    KeyField,
    RateField,
)
from lib_quant.market.models.market_record.market_record import MarketRecord
from lib_quant.market.utils.financial_parser.financial_parser import FinancialParser
from lib_shared.core.utils.field.field import Field

_NON_OIS_LABEL_RE = re.compile(
    r"term\s*sofr|average"
    r"|sofr.*\b1[\s-]?(?:m|mo|mos|month)\b"
    r"|\b1[\s-]?(?:m|mo|mos|month)\b.*sofr",
    re.IGNORECASE,
)

_DEFAULT_SWAP_FIELDS: tuple[FieldDefinition, ...] = (
    KeyField(
        name="tenor",
        description="swap tenor like '1Y', '2Y', '5Y', '10Y', '30Y'",
        synonyms=(
            "record_key",
            "term",
            "maturity",
            "name",
            "label",
            "rate_name",
            "description",
            "symbol",
        ),
    ),
    RateField(
        name="rate",
        required=True,
        description="par swap rate as shown (e.g. '4.52%')",
        synonyms=(
            "swap_rate",
            "par_rate",
            "fixed_rate",
            "mid",
            "mid_rate",
            "value",
            "last",
            "close",
            "previousday",
        ),
    ),
)


class SwapMarketSpec(TenorDataSpec):
    """
    Domain specification & validator for SOFR OIS par swap rates keyed by tenor.
    """

    domain: str = Field(default=MarketDomain.SWAP)
    description: str = Field(
        default="SOFR OIS (annual fixed vs compounded SOFR) par swap rates only"
    )
    fields: tuple[FieldDefinition, ...] = Field(default=_DEFAULT_SWAP_FIELDS)
    target_keys: list[str] = Field(default_factory=lambda: [p.label for p in DEFAULT_SWAP_TENORS])
    discrepancy_tolerance: float = Field(default=0.0005)
    excluded_keywords: tuple[str, ...] = Field(
        default=(
            "treasur",
            "t-bill",
            "bill",
            "prime",
            "libor",
            "fed funds",
            "federal funds",
            "mortgage",
            "mtge",
        )
    )

    @property
    def field_synonyms(self) -> dict[str, tuple[str, ...]]:
        base = super().field_synonyms
        return {
            "tenor": base["tenor"],
            "tenor_months": ("lengthinmonths", "length_in_months", "term_months"),
            **{k: v for k, v in base.items() if k != "tenor"},
        }

    @property
    def signal_keywords(self) -> tuple[str, ...]:
        return (
            "swap",
            "ois",
            "sofr",
            "overnight index",
            "par rate",
            "tenor",
            "lengthinmonths",
            "year",
        )

    def is_context_relevant(self, text: Any) -> bool:
        if not super().is_context_relevant(text):
            return False
        if text is None:
            return True
        return _NON_OIS_LABEL_RE.search(str(text)) is None

    def build_and_validate(
        self,
        raw_item: dict[str, Any],
        *,
        source_name: str,
        source_url: str,
        context_date: Any = None,
    ) -> MarketRecord | None:
        item = raw_item
        if self.normalize_key(self._extract_raw_key(raw_item)) is None:
            months = FinancialParser.parse_float(raw_item.get("tenor_months"))
            if months is not None and months > 0 and months.is_integer():
                item = {**raw_item, "tenor": Period(months=int(months)).label}
        return super().build_and_validate(
            item,
            source_name=source_name,
            source_url=source_url,
            context_date=context_date,
        )
