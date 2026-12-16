import datetime

import QuantLib as ql
from lib_shared.core.utils.field.field import Field
from pydantic import field_validator

from lib_quant.fixed_income.models.credit.bond.fixed_rate_bond.fixed_rate_bond import (
    FixedRateBond,
)

_PAR = 100.0


class ZeroCouponBond(FixedRateBond):
    """Bond paying only principal at maturity; price = 100 x discount factor.

    The yield convention lives in ``discount_factor_from_yield`` and
    ``yield_from_discount_factor``. The default compounds at ``frequency`` over
    the bond's day count, matching QuantLib pricing of the same bond.
    Subclasses override those two methods for market conventions.
    """

    coupon: float = Field(default=0.0)

    @field_validator("coupon")
    @classmethod
    def _require_zero_coupon(cls, value: float) -> float:
        if value != 0.0:
            raise ValueError(f"zero coupon bond requires coupon=0, got {value}")
        return value

    def days_to_maturity(
        self,
        settlement_date: datetime.date | None = None,
    ) -> int:
        if self.maturity_date is None:
            raise ValueError("missing maturity_date")
        settlement_date = settlement_date or self.calendar.as_of_date
        days = (self.maturity_date - settlement_date).days
        if days <= 0:
            raise ValueError(f"bond matured: {self.maturity_date} <= {settlement_date}")
        return days

    def time_to_maturity(
        self,
        settlement_date: datetime.date | None = None,
    ) -> float:
        settlement_date = settlement_date or self.calendar.as_of_date
        self.days_to_maturity(settlement_date)
        if self._day_count is None or self.maturity_date is None:
            raise ValueError("missing day count or maturity_date")
        return self._day_count.yearFraction(
            ql.Date(settlement_date.day, settlement_date.month, settlement_date.year),
            ql.Date(
                self.maturity_date.day,
                self.maturity_date.month,
                self.maturity_date.year,
            ),
        )

    def discount_factor_from_yield(
        self,
        value: float,
        settlement_date: datetime.date | None = None,
    ) -> float:
        n = self.frequency.frequency_per_year
        t = self.time_to_maturity(settlement_date)
        return (1.0 + value / n) ** (-n * t)

    def yield_from_discount_factor(
        self,
        value: float,
        settlement_date: datetime.date | None = None,
    ) -> float:
        n = self.frequency.frequency_per_year
        t = self.time_to_maturity(settlement_date)
        return n * (value ** (-1.0 / (n * t)) - 1.0)

    def price_from_yield(
        self,
        value: float,
        settlement_date: datetime.date | None = None,
    ) -> float:
        return _PAR * self.discount_factor_from_yield(value, settlement_date)

    def yield_from_price(
        self,
        value: float,
        settlement_date: datetime.date | None = None,
    ) -> float:
        return self.yield_from_discount_factor(value / _PAR, settlement_date)
