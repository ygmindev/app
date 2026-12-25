import re
from datetime import date, timedelta
from typing import Any

from lib_quant.datetime.models.calendar.calendar import Calendar
from lib_quant.datetime.models.period.period import Period
from lib_quant.fixed_income.models.credit.usd.us_treasury.us_treasury import (
    USTreasury,
)
from lib_quant.fixed_income.models.credit.usd.us_treasury_bill.us_treasury_bill import (
    USTreasuryBill,
)
from lib_quant.market.constants import (
    DEFAULT_TREASURY_TENORS,
    MarketDomain,
    TreasurySecurityType,
    ValidationSeverity,
)
from lib_quant.market.models.dataset.tenor_dataset import TenorDataset
from lib_quant.market.models.field_definition import (
    DateField,
    FieldDefinition,
    KeyField,
    PriceField,
    RateField,
    TextField,
)
from lib_quant.market.models.market_record.market_record import MarketRecord
from lib_quant.market.models.provenance.provenance import ValidationIssue
from lib_shared.core.utils.field.field import Field

_CUSIP_RE = re.compile(r"^[0-9A-Z]{9}$")
_COMBINED_PX_YLD_RE = re.compile(
    r"^\s*(?P<px>\d{2,3}(?:[-':]\d{1,2}\+?|\.\d+))\s*/\s*(?P<yld>[-+]?\d+\.\d+%?)\s*$"
)

_DEFAULT_TREASURY_FIELDS: tuple[FieldDefinition, ...] = (
    KeyField(
        name="tenor",
        description="maturity tenor like '3M', '6M', '1Y', '2Y', '5Y', '10Y', '30Y'",
        synonyms=(
            "record_key",
            "term",
            "name",
            "symbol",
            "benchmark",
            "instrument",
            "security",
            "short_name",
            "shortname",
        ),
    ),
    RateField(
        name="yield_rate",
        required=True,
        description="yield as shown on page (e.g. '4.23%')",
        synonyms=(
            "yield",
            "yield_to_maturity",
            "ytm",
            "last_yield",
            "par_yield",
            "rate",
            "last",
        ),
    ),
    PriceField(
        name="price",
        min_value=40.0,
        max_value=180.0,
        description="clean price per 100 par (e.g. '98.97' or '99-16+'), or null",
        synonyms=("clean_price", "bond_last_price", "last_price", "bid_price", "px"),
    ),
    RateField(
        name="coupon",
        min_value=0.0,
        max_value=0.20,
        description="coupon rate if shown (e.g. '4.625' or '0.000'), else null",
        synonyms=("coupon_rate", "cpn", "interest_rate"),
    ),
    DateField(
        name="maturity_date",
        description="maturity date string, or null",
        synonyms=("maturity", "mat_date", "maturitydate"),
    ),
    TextField(
        name="cusip",
        synonyms=("isin",),
    ),
    TextField(
        name="security_type",
        choices=tuple(m.value for m in TreasurySecurityType),
        synonyms=("issue", "type", "subtype", "instrument_type"),
    ),
)


class TreasuryDataset(TenorDataset):
    domain: str = Field(default=MarketDomain.TREASURY)
    description: str = Field(default="US Treasury market quotes")
    fields: tuple[FieldDefinition, ...] = Field(default=_DEFAULT_TREASURY_FIELDS)
    target_keys: list[str] = Field(
        default_factory=lambda: [p.label for p in DEFAULT_TREASURY_TENORS]
    )
    discrepancy_tolerance: float = Field(default=0.0005)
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

    def build_and_validate(
        self,
        raw_item: dict[str, Any],
        *,
        source_name: str,
        source_url: str,
        context_date: Any = None,
    ) -> MarketRecord | None:
        tenor = self._record_key(raw_item)
        if tenor is None:
            return None

        item = dict(raw_item)
        raw_yield = item.get("yield_rate")
        raw_price = item.get("price")
        for cell in (raw_price, raw_yield):
            if isinstance(cell, str) and "/" in cell:
                comb = _COMBINED_PX_YLD_RE.match(cell)
                if comb:
                    if raw_price is cell or raw_price is None:
                        item["price"] = comb.group("px")
                    if raw_yield is cell or raw_yield is None:
                        item["yield_rate"] = comb.group("yld")
                    break

        values, as_of_date, prov, issues = self._parse_market_fields(
            item,
            source_name=source_name,
            source_url=source_url,
            context_date=context_date,
        )

        coupon = values.get("coupon")
        sec_type = self._infer_security_type(
            tenor=tenor,
            raw_label=str(values.get("security_type") or ""),
        )
        prov.pop("security_type", None)
        if sec_type == TreasurySecurityType.BILL and coupon is None:
            coupon = 0.0

        price = values.get("price")
        if (
            price is not None
            and sec_type == TreasurySecurityType.BILL
            and not (85.0 <= price <= 102.0)
        ):
            issues.append(
                ValidationIssue(
                    field_name="price",
                    severity=ValidationSeverity.WARNING,
                    code="PRICE_OUT_OF_RANGE",
                    message=(
                        f"Discarded non-par clean price={price} on {tenor} "
                        f"(likely discount rate or yield change quote)"
                    ),
                )
            )
            price = None
            prov.pop("price", None)

        maturity_date = values.get("maturity_date")
        if maturity_date is not None:
            ref = as_of_date or date.today()
            if maturity_date <= ref - timedelta(days=5):
                issues.append(
                    ValidationIssue(
                        field_name="maturity_date",
                        severity=ValidationSeverity.WARNING,
                        code="MATURITY_IN_PAST",
                        message=f"Discarded maturity_date={maturity_date} <= as_of={ref}",
                    )
                )
                maturity_date = None
                prov.pop("maturity_date", None)

        raw_cusip = values.get("cusip")
        cusip = raw_cusip.upper() if raw_cusip and _CUSIP_RE.match(raw_cusip.upper()) else None
        if cusip is None:
            prov.pop("cusip", None)

        yield_rate = values.get("yield_rate")
        if yield_rate is None and price is None:
            return None

        implied_px = self._implied_clean_price(
            tenor=tenor,
            security_type=sec_type,
            yield_rate=yield_rate,
            coupon=coupon,
            maturity_date=maturity_date,
            as_of_date=as_of_date,
        )
        if price is not None and implied_px is not None:
            diff = abs(price - implied_px)
            if diff > self.max_price_model_diff:
                issues.append(
                    ValidationIssue(
                        field_name="price",
                        severity=ValidationSeverity.WARNING,
                        code="PRICE_YIELD_MISMATCH",
                        message=(
                            f"Clean price {price:.3f} deviates from implied "
                            f"price {implied_px:.3f} by {diff:.2f} pts"
                        ),
                    )
                )

        final_values: dict[str, Any] = {
            **values,
            "yield_rate": yield_rate,
            "price": price,
            "coupon": coupon,
            "maturity_date": maturity_date,
            "cusip": cusip,
            "security_type": sec_type,
        }
        return MarketRecord(
            record_key=tenor,
            as_of_date=as_of_date,
            values={k: v for k, v in final_values.items() if v is not None},
            primary_source=source_name,
            field_provenance=prov,
            issues=issues,
        )

    @staticmethod
    def _infer_security_type(
        tenor: str,
        raw_label: str = "",
    ) -> TreasurySecurityType:
        upper = raw_label.upper()
        if "TIPS" in upper or "INFLATION" in upper:
            return TreasurySecurityType.TIPS
        if "FRN" in upper or "FLOATING" in upper:
            return TreasurySecurityType.FRN
        if "BILL" in upper:
            return TreasurySecurityType.BILL
        if "NOTE" in upper:
            return TreasurySecurityType.NOTE
        if "BOND" in upper and ("20" in upper or "30" in upper or "LONG" in upper):
            return TreasurySecurityType.BOND

        years = Period.from_label(tenor) / Period(years=1)
        if years <= 1.05:
            return TreasurySecurityType.BILL
        if years <= 10.5:
            return TreasurySecurityType.NOTE
        return TreasurySecurityType.BOND

    @staticmethod
    def _implied_clean_price(
        *,
        tenor: str,
        security_type: TreasurySecurityType,
        yield_rate: float | None,
        coupon: float | None,
        maturity_date: date | None,
        as_of_date: date | None,
    ) -> float | None:
        if yield_rate is None:
            return None
        try:
            as_of = as_of_date or date.today()
            calendar = Calendar(as_of_date=as_of)
            is_bill = security_type == TreasurySecurityType.BILL or coupon == 0.0
            if is_bill:
                maturity = maturity_date or calendar.advance(Period.from_label(tenor), as_of)
                bill = USTreasuryBill(
                    calendar=calendar,
                    issue_date=as_of,
                    maturity_date=maturity,
                )
                return float(bill.price_from_yield(yield_rate))

            if coupon is None or maturity_date is None:
                return None
            note = USTreasury(
                calendar=calendar,
                issue_date=calendar.advance(Period(years=-1), as_of),
                maturity_date=maturity_date,
                coupon=coupon,
            )
            return float(note.price_from_yield(yield_rate))
        except (RuntimeError, ValueError):
            return None
