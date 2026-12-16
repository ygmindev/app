import datetime

import pytest
from pydantic import ValidationError

from lib_quant.datetime.constants import DayCount, Frequency
from lib_quant.datetime.models.calendar.calendar import Calendar
from lib_quant.fixed_income.models.credit.bond.zero_coupon_bond.zero_coupon_bond import (
    ZeroCouponBond,
)
from lib_quant.fixed_income.models.credit.credit.credit import Credit

AS_OF = datetime.date(2026, 11, 20)


def _zero(
    maturity: datetime.date = datetime.date(2036, 11, 20), **kwargs
) -> ZeroCouponBond:
    return ZeroCouponBond(
        calendar=Calendar(as_of_date=AS_OF, day_count=DayCount.ACT_365),
        issue_date=AS_OF,
        maturity_date=maturity,
        **kwargs,
    )


def test_zero_coupon_pricing_and_validation() -> None:
    bond = _zero()
    assert bond.coupon == 0.0
    with pytest.raises(ValidationError):
        _zero(coupon=0.05)

    t = bond.time_to_maturity()
    assert t == pytest.approx(3653 / 365)
    assert bond.price_from_yield(0.05) == pytest.approx(100 / (1 + 0.05 / 2) ** (2 * t))
    assert _zero(frequency=Frequency.ANNUAL).price_from_yield(0.05) == pytest.approx(
        100 / 1.05**t
    )

    for freq in (Frequency.ANNUAL, Frequency.SEMI_ANNUAL):
        b = _zero(frequency=freq)
        for yld in (0.0, 0.05, 0.12):
            assert b.yield_from_price(b.price_from_yield(yld)) == pytest.approx(
                yld, abs=1e-12
            )

    ql_settle = bond.ql.settlementDate()
    settlement = datetime.date(
        ql_settle.year(), ql_settle.month(), ql_settle.dayOfMonth()
    )
    assert bond.price_from_yield(0.045, settlement) == pytest.approx(
        Credit.price_from_yield(bond, 0.045), abs=1e-6
    )

    with pytest.raises(ValueError):
        _zero(maturity=datetime.date(2027, 1, 1)).price_from_yield(
            0.04, settlement_date=datetime.date(2027, 1, 1)
        )
