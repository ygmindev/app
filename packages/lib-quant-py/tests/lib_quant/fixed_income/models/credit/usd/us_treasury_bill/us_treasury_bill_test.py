import datetime

import pytest

from lib_quant.datetime.models.calendar.calendar import Calendar
from lib_quant.fixed_income.models.credit.bond.zero_coupon_bond.zero_coupon_bond import (
    ZeroCouponBond,
)
from lib_quant.fixed_income.models.credit.usd.us_treasury_bill.us_treasury_bill import (
    USTreasuryBill,
)

AS_OF = datetime.date(2026, 11, 20)


def _bill(maturity: datetime.date) -> USTreasuryBill:
    return USTreasuryBill(
        calendar=Calendar(as_of_date=AS_OF),
        issue_date=AS_OF,
        maturity_date=maturity,
    )


def test_tbill_pricing_inversion_and_maturity() -> None:
    short = _bill(datetime.date(2027, 2, 18))
    assert isinstance(short, ZeroCouponBond) and short.coupon == 0.0
    assert short.days_to_maturity() == 90
    assert short.price_from_yield(0.0423) == pytest.approx(100 / (1 + 0.0423 * 90 / 365))

    long_bill = _bill(datetime.date(2027, 10, 28))
    t = 342 / 365
    assert long_bill.price_from_yield(0.045) == pytest.approx(
        100 / ((1 + 0.045 / 2) * (1 + 0.045 * (t - 0.5)))
    )

    for mat in (
        datetime.date(2027, 2, 18),
        datetime.date(2027, 5, 20),
        datetime.date(2027, 10, 28),
    ):
        b = _bill(mat)
        for yld in (0.001, 0.0423, 0.08):
            assert b.yield_from_price(b.price_from_yield(yld)) == pytest.approx(yld)

    with pytest.raises(ValueError):
        short.price_from_yield(0.04, settlement_date=datetime.date(2027, 2, 18))
