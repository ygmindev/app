from datetime import date
from typing import ClassVar

from lib_shared.core.utils.field.field import Field

from lib_quant.datetime.models.calendar.calendar import Calendar
from lib_quant.datetime.models.period.period import Period
from lib_quant.fixed_income.models.credit.usd.us_treasury.us_treasury import (
    USTreasury,
)
from lib_quant.fixed_income.models.credit.usd.us_treasury_bill.us_treasury_bill import (
    USTreasuryBill,
)
from lib_quant.market.constants import TreasurySecurityType
from lib_quant.market.models.market_record.base_market_record import BaseMarketRecord
from lib_quant.market.utils.financial_parser.financial_parser import FinancialParser

class TreasuryRateRecord(BaseMarketRecord):
    """
    Canonical US Treasury market record (Bills, Notes, Bonds, TIPS, FRNs).

    Rates (`yield_rate`, `coupon`) are normalized decimals (e.g. 0.0450 for 4.50%).
    `price` is clean price per $100 par (e.g. 99.875).
    """

    MERGEABLE_FIELDS: ClassVar[tuple[str, ...]] = (
        "yield_rate",
        "price",
        "coupon",
        "maturity_date",
        "issue_date",
        "as_of_date",
        "cusip",
        "security_type",
    )

    TIME_VARYING_FIELDS: ClassVar[tuple[str, ...]] = ("yield_rate", "price")

    tenor: str
    security_type: TreasurySecurityType = Field(default=TreasurySecurityType.NOTE)
    yield_rate: float | None = Field(default=None)
    price: float | None = Field(default=None)
    coupon: float | None = Field(default=None)
    maturity_date: date | None = Field(default=None)
    issue_date: date | None = Field(default=None)
    cusip: str | None = Field(default=None)

    @property
    def period(self) -> Period | None:
        return FinancialParser.tenor_to_period(self.tenor)

    @property
    def is_bill(self) -> bool:
        return self.security_type == TreasurySecurityType.BILL or self.coupon == 0.0

    def to_instrument(
        self,
        as_of_date: date | None = None,
    ) -> USTreasury | USTreasuryBill | None:
        """lib-quant instrument for this quote, or None when under-specified."""
        as_of = as_of_date or self.as_of_date or date.today()
        calendar = Calendar(as_of_date=as_of)

        if self.is_bill:
            maturity = self.maturity_date
            if maturity is None and self.period is not None:
                maturity = calendar.advance(self.period, as_of)
            if maturity is None:
                return None
            return USTreasuryBill(
                calendar=calendar,
                issue_date=self.issue_date or as_of,
                maturity_date=maturity,
            )

        if self.coupon is None or self.maturity_date is None:
            return None
        return USTreasury(
            calendar=calendar,
            issue_date=self.issue_date or calendar.advance(Period(years=-1), as_of),
            maturity_date=self.maturity_date,
            coupon=self.coupon,
        )

    def implied_clean_price(self, as_of_date: date | None = None) -> float | None:
        """Clean price implied by `yield_rate` under Treasury market conventions."""
        if self.yield_rate is None:
            return None
        try:
            instrument = self.to_instrument(as_of_date)
            if instrument is None:
                return None
            return float(instrument.price_from_yield(self.yield_rate))
        except (RuntimeError, ValueError):
            return None
