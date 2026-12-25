import re
from typing import Any

from lib_quant.datetime.constants import DATE_UNIT_ALIASES, DateUnit
from lib_quant.datetime.models.period.period import Period
from lib_quant.market.models.dataset.dataset import Dataset
from lib_shared.core.utils.is_listlike.is_listlike import is_listlike
from pydantic import field_validator

_OVERNIGHT_ALIASES: frozenset[str] = frozenset({"ON", "O/N", "OVERNIGHT"})
_BILL_WEEK_TENORS: dict[float, Period] = {
    4: Period(months=1),
    8: Period(months=2),
    13: Period(months=3),
    17: Period(months=4),
    26: Period(months=6),
    52: Period(years=1),
}
_UNIT_PATTERN = "|".join(sorted(DATE_UNIT_ALIASES, key=len, reverse=True))
_UNIT_WORD_PATTERN = "|".join(
    sorted(
        (
            alias
            for alias, unit in DATE_UNIT_ALIASES.items()
            if alias in {unit.name, f"{unit.name}S"}
        ),
        key=len,
        reverse=True,
    )
)
_UNIT_FIRST_RE = re.compile(rf"(?P<unit>{_UNIT_WORD_PATTERN})[\s_\-]*0?(?P<num>\d{{1,3}})")
_SYMBOL_TENOR_RE = re.compile(
    rf"(?:TMUBMUSD|BC_|^US|^UST|^T)0?(?P<num>\d{{1,2}})(?P<unit>{_UNIT_PATTERN})"
    r"T?(?:$|[=_\s])"
)
_PROSE_TENOR_RE = re.compile(
    rf"(?:^|\b)(?<!\d\.)0?(?P<num>\d{{1,3}}(?:\.\d+)?)\s*[-_]?\s*(?P<unit>{_UNIT_PATTERN})(?:\b|$)"
)


def _period_from_num_unit(num: str, unit: str) -> Period:
    if DATE_UNIT_ALIASES[unit] == DateUnit.WEEK and float(num) in _BILL_WEEK_TENORS:
        return _BILL_WEEK_TENORS[float(num)]
    return Period.from_label(f"{num}{unit}")


class TenorDataset(Dataset):
    @field_validator("target_keys", mode="before")
    @classmethod
    def _coerce_tenor_keys(cls, value: Any) -> Any:
        if is_listlike(value):
            return [
                (item if isinstance(item, Period) else Period.from_label(item)).label
                for item in value
            ]
        return value

    @staticmethod
    def parse_tenor(raw: Any) -> Period | None:
        """Period for a market tenor label such as `10Y`, `TMUBMUSD10Y` or `13 Week`; else None."""
        if raw is None:
            return None
        text = str(raw).strip()
        if not text:
            return None

        if re.sub(r"[\s_\-]+", "", text).upper() in _OVERNIGHT_ALIASES:
            return Period(days=1)

        upper = text.upper()
        unit_first = _UNIT_FIRST_RE.fullmatch(upper)
        if unit_first is not None:
            return _period_from_num_unit(unit_first.group("num"), unit_first.group("unit"))

        match = _SYMBOL_TENOR_RE.search(upper) or _PROSE_TENOR_RE.search(upper)
        if match is None:
            return None
        return _period_from_num_unit(match.group("num"), match.group("unit"))

    def normalize_key(self, raw_key: Any) -> str | None:
        period = self.parse_tenor(raw_key)
        return period.label if period is not None else None
