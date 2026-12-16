import re
from datetime import date, timedelta
from typing import Any

from lib_shared.core.utils.field.field import Field
from lib_shared.core.utils.is_listlike.is_listlike import is_listlike
from pydantic import field_validator

from lib_quant.market.constants import (
    DEFAULT_TREASURY_TENORS,
    MarketDomain,
    TreasurySecurityType,
    ValidationSeverity,
)
from lib_quant.market.models.market_record.treasury_rate_record import (
    TreasuryRateRecord,
)
from lib_quant.market.models.market_spec.base_market_spec import BaseMarketSpec
from lib_quant.market.models.provenance.provenance import (
    FieldProvenance,
    ValidationIssue,
)
from lib_quant.market.utils.financial_parser.financial_parser import FinancialParser

_CUSIP_RE = re.compile(r"^[0-9A-Z]{9}$")

class TreasuryMarketSpec(BaseMarketSpec[TreasuryRateRecord]):
    """
    Domain specification & deterministic quant validator for US Treasury securities.

    Validates rate bounds, clean-price bounds (catching T-Bill discount-rate quotes
    masquerading as clean prices), maturity ordering, T-Bill zero-coupon invariants,
    and QuantLib clean-price vs yield consistency.
    """

    domain: MarketDomain = Field(default=MarketDomain.TREASURY)
    target_keys: list[str] = Field(
        default_factory=lambda: [p.label for p in DEFAULT_TREASURY_TENORS]
    )
    required_fields: tuple[str, ...] = Field(default=("yield_rate",))
    desired_fields: tuple[str, ...] = Field(default=("yield_rate", "as_of_date"))
    discrepancy_tolerance: float = Field(default=0.0005)
    derive_missing_price: bool = Field(default=False)
    max_price_model_diff: float = Field(default=3.5)
    excluded_keywords: tuple[str, ...] = Field(
        default=(
            "sofr",
            "swap",
            "ois",
            "libor",
            "prime",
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
    def record_cls(self) -> type[TreasuryRateRecord]:
        return TreasuryRateRecord

    @property
    def primary_field(self) -> str:
        return "yield_rate"

    @property
    def field_synonyms(self) -> dict[str, tuple[str, ...]]:
        return {
            "tenor": (
                "tenor",
                "term",
                "name",
                "symbol",
                "benchmark",
                "instrument",
                "security",
                "short_name",
                "shortname",
            ),
            "security_type": (
                "issue",
                "security_type",
                "type",
                "subtype",
                "instrument_type",
            ),
            "yield_rate": (
                "yield",
                "yield_to_maturity",
                "ytm",
                "yield_rate",
                "last_yield",
                "par_yield",
                "rate",
                "last",
            ),
            "price": (
                "price",
                "clean_price",
                "bond_last_price",
                "last_price",
                "bid_price",
                "px",
            ),
            "coupon": (
                "coupon",
                "coupon_rate",
                "cpn",
                "interest_rate",
            ),
            "maturity_date": (
                "maturity",
                "maturity_date",
                "mat_date",
                "maturitydate",
            ),
            "as_of_date": (
                "as_of_date",
                "as_of",
                "date",
                "new_date",
                "effective_date",
                "last_time",
                "updated_at",
                "price_date",
                "timestamp",
            ),
            "cusip": ("cusip", "isin"),
        }

    @property
    def signal_keywords(self) -> tuple[str, ...]:
        return (
            "treasury",
            "tenor",
            "maturity",
            "coupon",
            "yield",
            "price",
            "bill",
            "note",
            "bond",
            "3 month",
            "6 month",
            "10 year",
            "30 year",
            "tmubmusd",
            "bc_10year",
        )

    @property
    def llm_schema_description(self) -> str:
        return (
            "Extract US Treasury market quotes. Each item in `records` MUST contain:\n"
            "- `tenor`: string like '3M', '6M', '1Y', '2Y', '5Y', '10Y', '30Y'\n"
            "- `security_type`: optional 'BILL' | 'NOTE' | 'BOND'\n"
            "- `yield_rate`: string or number as shown on page (e.g. '4.23%')\n"
            "- `price`: clean price per 100 par (e.g. '98.97' or '99-16+'), or null\n"
            "- `coupon`: coupon rate if shown (e.g. '4.625' or '0.000'), else null\n"
            "- `maturity_date`: maturity date string (e.g. '02/18/2027'), or null\n"
            "- `as_of_date`: quote date string (e.g. '11/20/2026'), or null\n"
            "- `raw_evidence`: exact verbatim substring proving the yield/price."
        )

    def normalize_key(self, raw_key: Any) -> str | None:
        return FinancialParser.parse_tenor(raw_key)

    def primary_metric(self, record: TreasuryRateRecord) -> float | None:
        return record.yield_rate

    def build_and_validate(
        self,
        raw_item: dict[str, Any],
        *,
        source_name: str,
        source_url: str,
        context_date: Any = None,
    ) -> TreasuryRateRecord | None:
        raw_tenor = (
            raw_item.get("tenor")
            or raw_item.get("record_key")
            or raw_item.get("symbol")
            or raw_item.get("name")
        )
        if not self.is_context_relevant(raw_tenor):
            return None
        tenor = self.normalize_key(raw_tenor)
        if not tenor:
            return None
        if self.target_keys and tenor not in self.target_keys:
            return None

        issues: list[ValidationIssue] = []
        prov: dict[str, FieldProvenance] = {}

        def _track(field_name: str, raw_val: Any) -> None:
            if raw_val is not None:
                prov[field_name] = self._make_provenance(
                    raw_val=raw_val,
                    source_name=source_name,
                    source_url=source_url,
                )

        raw_yield = raw_item.get("yield_rate")
        yield_rate = FinancialParser.parse_rate(raw_yield)
        if yield_rate is not None:
            if not (-0.02 <= yield_rate <= 0.25):
                issues.append(
                    ValidationIssue(
                        field_name="yield_rate",
                        severity=ValidationSeverity.ERROR,
                        code="YIELD_OUT_OF_RANGE",
                        message=f"Implausible Treasury yield_rate={yield_rate:.6f}",
                    )
                )
                yield_rate = None
            else:
                _track("yield_rate", raw_yield)

        raw_coupon = raw_item.get("coupon")
        coupon = FinancialParser.parse_rate(raw_coupon)
        if coupon is not None:
            if not (0.0 <= coupon <= 0.20):
                issues.append(
                    ValidationIssue(
                        field_name="coupon",
                        severity=ValidationSeverity.WARNING,
                        code="COUPON_OUT_OF_RANGE",
                        message=f"Rejected implausible coupon={coupon:.6f}",
                    )
                )
                coupon = None
            else:
                _track("coupon", raw_coupon)

        sec_type = FinancialParser.infer_treasury_security_type(
            tenor=tenor,
            raw_label=str(raw_item.get("security_type") or ""),
            coupon=coupon,
        )
        if sec_type == TreasurySecurityType.BILL and coupon is None:
            coupon = 0.0

        raw_price = raw_item.get("price")
        price = FinancialParser.parse_price(raw_price)
        if price is not None:
            is_valid_price = 40.0 <= price <= 180.0
            if sec_type == TreasurySecurityType.BILL and not (85.0 <= price <= 102.0):
                is_valid_price = False
            if not is_valid_price:
                issues.append(
                    ValidationIssue(
                        field_name="price",
                        severity=ValidationSeverity.WARNING,
                        code="IMPLAUSIBLE_CLEAN_PRICE",
                        message=(
                            f"Discarded non-par clean price={price} on {tenor} "
                            f"(likely discount rate or yield change quote)"
                        ),
                    )
                )
                price = None
            else:
                _track("price", raw_price)

        raw_as_of = raw_item.get("as_of_date")
        as_of_date = FinancialParser.parse_date(raw_as_of)
        if as_of_date is not None:
            _track("as_of_date", raw_as_of)
        elif context_date is not None:
            parsed_ctx = FinancialParser.parse_date(context_date)
            if parsed_ctx is not None:
                as_of_date = parsed_ctx
                _track("as_of_date", context_date)

        raw_maturity = raw_item.get("maturity_date")
        maturity_date = FinancialParser.parse_date(raw_maturity)
        if maturity_date is not None:
            ref = as_of_date or date.today()
            if maturity_date <= ref - timedelta(days=5):
                issues.append(
                    ValidationIssue(
                        field_name="maturity_date",
                        severity=ValidationSeverity.WARNING,
                        code="MATURITY_IN_PAST",
                        message=(
                            f"Discarded maturity_date={maturity_date} <= as_of={ref}"
                        ),
                    )
                )
                maturity_date = None
            else:
                _track("maturity_date", raw_maturity)

        raw_cusip = raw_item.get("cusip")
        cusip: str | None = None
        if raw_cusip is not None:
            cand = str(raw_cusip).strip().upper()
            if _CUSIP_RE.match(cand):
                cusip = cand
                _track("cusip", raw_cusip)

        if yield_rate is None and price is None:
            return None

        record = TreasuryRateRecord(
            record_key=tenor,
            tenor=tenor,
            security_type=sec_type,
            yield_rate=yield_rate,
            price=price,
            coupon=coupon,
            maturity_date=maturity_date,
            as_of_date=as_of_date,
            cusip=cusip,
            primary_source=source_name,
            field_provenance=prov,
            issues=issues,
        )

        implied_px = record.implied_clean_price()
        if record.price is not None and implied_px is not None:
            diff = abs(record.price - implied_px)
            if diff > self.max_price_model_diff:
                record.issues.append(
                    ValidationIssue(
                        field_name="price",
                        severity=ValidationSeverity.WARNING,
                        code="PRICE_YIELD_MISMATCH",
                        message=(
                            f"Clean price {record.price:.3f} deviates from implied "
                            f"price {implied_px:.3f} by {diff:.2f} pts"
                        ),
                    )
                )
        elif (
            record.price is None
            and self.derive_missing_price
            and implied_px is not None
        ):
            record.price = round(implied_px, 4)

        return record
