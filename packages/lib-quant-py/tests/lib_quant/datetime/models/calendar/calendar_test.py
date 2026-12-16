import datetime

from lib_quant.datetime.constants import BusinessDayConvention, DayCount, Region
from lib_quant.datetime.models.calendar.calendar import Calendar


def test_explicit_enum_fields_keep_their_quantlib_conversions() -> None:
    calendar = Calendar(
        as_of_date=datetime.date(2026, 11, 20),
        day_count=DayCount.ACT_360,
        region=Region.US,
        business_day_convention=BusinessDayConvention.FOLLOWING,
    )
    assert calendar.day_count is DayCount.ACT_360
    assert calendar.year_fraction(datetime.date(2027, 2, 18)) == 90 / 360
    assert calendar.region.ql is not None
    assert calendar.business_day_convention.ql is not None
