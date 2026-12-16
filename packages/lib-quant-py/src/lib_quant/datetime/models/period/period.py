import datetime
import re

import QuantLib as ql
from dateutil.relativedelta import relativedelta
from lib_shared.core.utils.base_model.base_model import BaseModel
from pydantic import ConfigDict

from lib_quant.datetime.constants import DATE_UNIT_ALIASES, DateUnit

_CANONICAL_DECIMALS = 9
_LABEL_RE = re.compile(r"^\s*(?P<num>\d+(?:\.\d+)?)\s*[-_]?\s*(?P<unit>[A-Za-z]+)\s*$")


def _format_number(value: float) -> str:
    return str(int(value)) if float(value).is_integer() else f"{value:g}"


class Period(BaseModel):
    """Calendar duration expressed in mixed units.

    Equality and hashing use the canonical duration (months and days folded
    together), e.g. ``Period(years=1) == Period(months=12)`` and
    ``Period(weeks=1) == Period(days=7)``. Months and days are not converted into
    each other, so ``Period(months=1) != Period(days=30)``. Instances are immutable
    so the hash stays valid.
    """

    model_config = ConfigDict(frozen=True)

    days: float | None = None
    months: float | None = None
    quarters: float | None = None
    weeks: float | None = None
    years: float | None = None

    @property
    def canonical(self) -> tuple[float, float]:
        """Return ``(total_months, total_days)`` with all units folded together."""
        total_months = (
            (self.years or 0) * 12 + (self.quarters or 0) * 3 + (self.months or 0)
        )
        total_days = (self.weeks or 0) * 7 + (self.days or 0)
        return (
            round(float(total_months), _CANONICAL_DECIMALS),
            round(float(total_days), _CANONICAL_DECIMALS),
        )

    @property
    def label(self) -> str:
        """Canonical tenor label, e.g. ``"3M"``, ``"10Y"``, ``"1W"``, ``"1D"``.

        Whole years are written in years, other month counts in months, and
        day-only durations in weeks when divisible by 7, else days. Equal periods
        always share a label.
        """
        months, days = self.canonical
        if months and not days:
            if months % 12 == 0:
                return f"{_format_number(months / 12)}Y"
            return f"{_format_number(months)}M"
        if days and not months:
            if days % 7 == 0:
                return f"{_format_number(days / 7)}W"
            return f"{_format_number(days)}D"
        if not months and not days:
            return "0D"
        return f"{_format_number(months)}M+{_format_number(days)}D"

    @classmethod
    def from_label(cls, label: str) -> "Period":
        """Parse a tenor such as ``"3M"``, ``"10Y"``, ``"2 Weeks"`` or ``"30-Year"``."""
        match = _LABEL_RE.match(label)
        unit = DATE_UNIT_ALIASES.get(match.group("unit").upper()) if match else None
        if match is None or unit is None:
            raise ValueError(f"Invalid period label: {label!r}")
        return cls(**{DateUnit(unit).period_field: float(match.group("num"))})

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Period):
            return NotImplemented
        return self.canonical == other.canonical

    def __hash__(self) -> int:
        return hash(self.canonical)

    def __truediv__(
        self,
        other: "Period",
    ) -> float:
        days = (
            (self.years or 0) * 365
            + (self.months or 0) * 30
            + (self.days or 0)
            + (self.weeks or 0) * 7
            + (self.quarters or 0) * 90
        )
        other_days = (
            (other.years or 0) * 365
            + (other.months or 0) * 30
            + (other.days or 0)
            + (other.weeks or 0) * 7
            + (other.quarters or 0) * 90
        )
        if other_days == 0:
            raise ValueError("Divide by zero")
        return days / other_days

    def __floordiv__(
        self,
        other: "Period",
    ) -> int:
        return int(self.__truediv__(other))

    @property
    def ql(self) -> ql.Period:
        period = ql.Period()
        if self.years is not None:
            period += ql.Period(int(self.years), ql.Years)
        if self.months is not None:
            period += ql.Period(int(self.months), ql.Months)
        if self.weeks is not None:
            period += ql.Period(int(self.weeks), ql.Weeks)
        if self.days is not None:
            period += ql.Period(int(self.days), ql.Days)
        if self.quarters is not None:
            period += ql.Period(int(self.quarters * 3), ql.Months)
        return period

    @classmethod
    def from_date(
        cls,
        end: datetime.date,
        start: datetime.date | None = None,
        unit: DateUnit = DateUnit.DAY,
    ) -> "Period":
        from lib_quant.app.models.quant_settings.quant_settings import QuantSettings

        start = start or QuantSettings.get().calendar.as_of_date

        match unit:
            case DateUnit.DAY:
                return cls(days=(end - start).days)
            case DateUnit.WEEK:
                return cls(weeks=(end - start).days / 7)

        delta = relativedelta(end, start)
        n_months = delta.years * 12 + delta.months

        month_mark = start + relativedelta(months=n_months)
        remaining = (end - month_mark).days
        if remaining:
            n_days_next_month = (
                (month_mark + relativedelta(months=1)) - month_mark
            ).days
            n_months += remaining / n_days_next_month

        match unit:
            case DateUnit.MONTH:
                return cls(months=n_months)
            case DateUnit.QUARTER:
                return cls(quarters=n_months / 3)
            case DateUnit.YEAR:
                return cls(years=n_months / 12)

        raise ValueError(f"Unsupported unit: {unit}")
