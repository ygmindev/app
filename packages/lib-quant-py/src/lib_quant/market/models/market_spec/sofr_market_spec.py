from typing import Any

from lib_shared.core.utils.field.field import Field

from lib_quant.datetime.models.period.period import Period
from lib_quant.market.constants import (
    DEFAULT_SOFR_KEYS,
    MarketDomain,
    SofrRateType,
    ValidationSeverity,
)
from lib_quant.market.models.market_record.sofr_rate_record import SofrRateRecord
from lib_quant.market.models.market_spec.base_market_spec import BaseMarketSpec
from lib_quant.market.models.provenance.provenance import (
    FieldProvenance,
    ValidationIssue,
)
from lib_quant.market.utils.financial_parser.financial_parser import FinancialParser

_SOFR_TENOR_BY_TYPE: dict[str, Period] = {
    SofrRateType.OVERNIGHT: Period(days=1),
    SofrRateType.AVG_30D: Period(months=1),
    SofrRateType.AVG_90D: Period(months=3),
    SofrRateType.AVG_180D: Period(months=6),
    SofrRateType.TERM_1M: Period(months=1),
    SofrRateType.TERM_3M: Period(months=3),
    SofrRateType.TERM_6M: Period(months=6),
    SofrRateType.TERM_12M: Period(years=1),
}


class SofrMarketSpec(BaseMarketSpec[SofrRateRecord]):
    """
    Domain specification & deterministic validator for SOFR rates, compounded averages
    and Term SOFR benchmarks.
    """

    domain: MarketDomain = Field(default=MarketDomain.SOFR)
    target_keys: list[str] = Field(default_factory=lambda: list(DEFAULT_SOFR_KEYS))
    required_fields: tuple[str, ...] = Field(default=("rate",))
    desired_fields: tuple[str, ...] = Field(default=("rate", "as_of_date"))
    discrepancy_tolerance: float = Field(default=0.0002)
    as_of_tolerance_days: int = Field(default=1)

    @property
    def record_cls(self) -> type[SofrRateRecord]:
        return SofrRateRecord

    @property
    def field_synonyms(self) -> dict[str, tuple[str, ...]]:
        return {
            "rate_type": (
                "rate_type",
                "type",
                "benchmark",
                "name",
                "description",
                "rate_name",
            ),
            "rate": (
                "rate",
                "percentrate",
                "percent_rate",
                "value",
                "sofr",
                "yield",
                "last",
            ),
            "as_of_date": (
                "as_of_date",
                "effectivedate",
                "effective_date",
                "date",
                "updated_at",
            ),
        }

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

    @property
    def llm_schema_description(self) -> str:
        return (
            "Extract SOFR benchmark rates. Each item in `records` MUST contain:\n"
            "- `rate_type`: 'OVERNIGHT' | 'AVG_30D' | 'AVG_90D' | 'AVG_180D' | "
            "'TERM_1M' | 'TERM_3M' | 'TERM_6M' | 'TERM_12M'\n"
            "- `rate`: rate string/number (e.g. '3.91%')\n"
            "- `as_of_date`: effective date string\n"
            "- `raw_evidence`: exact verbatim substring from the input."
        )

    def normalize_key(self, raw_key: Any) -> str | None:
        parsed = FinancialParser.parse_sofr_rate_type(raw_key)
        return parsed.value if parsed is not None else None

    def primary_metric(self, record: SofrRateRecord) -> float | None:
        return record.rate

    def build_and_validate(
        self,
        raw_item: dict[str, Any],
        *,
        source_name: str,
        source_url: str,
        context_date: Any = None,
    ) -> SofrRateRecord | None:
        raw_type = (
            raw_item.get("rate_type")
            or raw_item.get("record_key")
            or raw_item.get("type")
            or raw_item.get("name")
        )
        rate_type = FinancialParser.parse_sofr_rate_type(raw_type)
        if rate_type is None:
            return None
        if self.target_keys and rate_type.value not in self.target_keys:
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
        if rate is not None:
            if not (-0.02 <= rate <= 0.25):
                issues.append(
                    ValidationIssue(
                        field_name="rate",
                        severity=ValidationSeverity.ERROR,
                        code="SOFR_RATE_OUT_OF_RANGE",
                        message=f"Implausible SOFR rate={rate:.6f}",
                    )
                )
                rate = None
            else:
                _track("rate", raw_rate)

        if rate is None:
            return None

        raw_dt = raw_item.get("as_of_date")
        as_of_date = FinancialParser.parse_date(raw_dt)
        if as_of_date is not None:
            _track("as_of_date", raw_dt)
        elif context_date is not None:
            as_of_date = FinancialParser.parse_date(context_date)
            if as_of_date is not None:
                _track("as_of_date", context_date)

        return SofrRateRecord(
            record_key=rate_type.value,
            rate_type=rate_type,
            tenor=_SOFR_TENOR_BY_TYPE.get(rate_type.value, Period(days=1)).label,
            rate=rate,
            as_of_date=as_of_date,
            primary_source=source_name,
            field_provenance=prov,
            issues=issues,
        )
