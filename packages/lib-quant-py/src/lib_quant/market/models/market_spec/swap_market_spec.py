import re
from typing import Any

from lib_shared.core.utils.field.field import Field
from lib_shared.core.utils.is_listlike.is_listlike import is_listlike
from pydantic import field_validator

from lib_quant.datetime.models.period.period import Period
from lib_quant.market.constants import (
    DEFAULT_SWAP_TENORS,
    MarketDomain,
    ValidationSeverity,
)
from lib_quant.market.models.market_record.swap_rate_record import SwapRateRecord
from lib_quant.market.models.market_spec.base_market_spec import BaseMarketSpec
from lib_quant.market.models.provenance.provenance import (
    FieldProvenance,
    ValidationIssue,
)
from lib_quant.market.utils.financial_parser.financial_parser import FinancialParser

_NON_OIS_LABEL_RE = re.compile(
    r"term\s*sofr|average"
    r"|sofr.*\b1[\s-]?(?:m|mo|mos|month)\b"
    r"|\b1[\s-]?(?:m|mo|mos|month)\b.*sofr",
    re.IGNORECASE,
)

class SwapMarketSpec(BaseMarketSpec[SwapRateRecord]):
    """
    Domain specification & validator for SOFR OIS par swap rates keyed by tenor.
    """

    domain: MarketDomain = Field(default=MarketDomain.SWAP)
    target_keys: list[str] = Field(
        default_factory=lambda: [p.label for p in DEFAULT_SWAP_TENORS]
    )
    required_fields: tuple[str, ...] = Field(default=("rate",))
    desired_fields: tuple[str, ...] = Field(default=("rate", "as_of_date"))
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

    @field_validator("target_keys", mode="before")
    @classmethod
    def _coerce_tenor_keys(cls, value: Any) -> Any:
        """Accept ``Period`` objects or tenor strings; store canonical labels."""
        if is_listlike(value):
            return [FinancialParser.as_tenor_label(item) for item in value]
        return value

    @property
    def record_cls(self) -> type[SwapRateRecord]:
        return SwapRateRecord

    @property
    def field_synonyms(self) -> dict[str, tuple[str, ...]]:
        return {
            "tenor": (
                "tenor",
                "term",
                "maturity",
                "name",
                "label",
                "rate_name",
                "description",
                "symbol",
            ),
            "tenor_months": (
                "lengthinmonths",
                "length_in_months",
                "tenor_months",
                "term_months",
            ),
            "rate": (
                "rate",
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
            "as_of_date": (
                "as_of_date",
                "previousdaydate",
                "as_of",
                "date",
                "effective_date",
                "updated_at",
                "timestamp",
            ),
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

    @property
    def llm_schema_description(self) -> str:
        return (
            "Extract SOFR OIS (annual fixed vs compounded SOFR) par swap rates "
            "only; ignore Treasuries, Term SOFR swaps, and money-market rates. "
            "Each item in `records` MUST "
            "contain:\n"
            "- `tenor`: string like '1Y', '2Y', '5Y', '10Y', '30Y'\n"
            "- `rate`: rate as shown (e.g. '4.52%')\n"
            "- `as_of_date`: quote date string, or null\n"
            "- `raw_evidence`: exact verbatim substring proving the rate."
        )

    def is_context_relevant(self, text: Any) -> bool:
        if not super().is_context_relevant(text):
            return False
        if text is None:
            return True
        return _NON_OIS_LABEL_RE.search(str(text)) is None

    def normalize_key(self, raw_key: Any) -> str | None:
        return FinancialParser.parse_tenor(raw_key)

    def primary_metric(self, record: SwapRateRecord) -> float | None:
        return record.rate

    def build_and_validate(
        self,
        raw_item: dict[str, Any],
        *,
        source_name: str,
        source_url: str,
        context_date: Any = None,
    ) -> SwapRateRecord | None:
        raw_label = (
            raw_item.get("tenor")
            or raw_item.get("record_key")
            or raw_item.get("name")
            or raw_item.get("symbol")
        )
        if not self.is_context_relevant(raw_label):
            return None
        tenor = self.normalize_key(raw_label)
        if tenor is None:
            months = FinancialParser.parse_float(raw_item.get("tenor_months"))
            if months is not None and months > 0 and months.is_integer():
                tenor = Period(months=int(months)).label
        if tenor is None:
            return None
        if self.target_keys and tenor not in self.target_keys:
            return None

        prov: dict[str, FieldProvenance] = {}
        issues: list[ValidationIssue] = []

        def _track(fname: str, rval: Any) -> None:
            if rval is not None:
                prov[fname] = self._make_provenance(
                    raw_val=rval,
                    source_name=source_name,
                    source_url=source_url,
                )

        raw_rate = raw_item.get("rate")
        rate = FinancialParser.parse_rate(raw_rate)
        if rate is None:
            return None
        if not (-0.02 <= rate <= 0.25):
            issues.append(
                ValidationIssue(
                    field_name="rate",
                    severity=ValidationSeverity.ERROR,
                    code="SWAP_RATE_OUT_OF_RANGE",
                    message=f"Implausible SOFR OIS {tenor} rate={rate:.6f}",
                )
            )
            rate = None
        else:
            _track("rate", raw_rate)

        raw_dt = raw_item.get("as_of_date")
        as_of_date = FinancialParser.parse_date(raw_dt)
        if as_of_date is not None:
            _track("as_of_date", raw_dt)
        elif context_date is not None:
            as_of_date = FinancialParser.parse_date(context_date)
            if as_of_date is not None:
                _track("as_of_date", context_date)

        return SwapRateRecord(
            record_key=tenor,
            tenor=tenor,
            rate=rate,
            as_of_date=as_of_date,
            primary_source=source_name,
            field_provenance=prov,
            issues=issues,
        )
