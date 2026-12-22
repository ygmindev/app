import datetime
import math

from lib_quant.fixed_income.models.credit.bond.zero_coupon_bond.zero_coupon_bond import (
    ZeroCouponBond,
)

_HALF_YEAR_DAYS = 182
_YEAR_DAYS = 365.0


class USTreasuryBill(ZeroCouponBond):
    """T-bill quoted on a bond-equivalent yield (actual/365).

    Up to 182 days the yield is simple interest. Beyond that it assumes one
    semi-annual compounding step, so the inverse is a quadratic.
    """

    def time_to_maturity(
        self,
        settlement_date: datetime.date | None = None,
    ) -> float:
        return self.days_to_maturity(settlement_date) / _YEAR_DAYS

    def discount_factor_from_yield(
        self,
        value: float,
        settlement_date: datetime.date | None = None,
    ) -> float:
        days = self.days_to_maturity(settlement_date)
        t = days / _YEAR_DAYS
        if days <= _HALF_YEAR_DAYS:
            return 1.0 / (1.0 + value * t)
        return 1.0 / ((1.0 + value / 2.0) * (1.0 + value * (t - 0.5)))

    def yield_from_discount_factor(
        self,
        value: float,
        settlement_date: datetime.date | None = None,
    ) -> float:
        days = self.days_to_maturity(settlement_date)
        t = days / _YEAR_DAYS
        if days <= _HALF_YEAR_DAYS:
            return (1.0 / value - 1.0) / t
        a = (t - 0.5) / 2.0
        c = 1.0 - 1.0 / value
        return (-t + math.sqrt(t * t - 4.0 * a * c)) / (2.0 * a)
