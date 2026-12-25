import re
from typing import Any

from lib_quant.market.models.field_definition.number_field import NumberField

_THIRTY_SECONDS_RE = re.compile(
    r"^\s*(?P<handle>\d{2,3})\s*[-':]\s*(?P<ticks>\d{1,2})"
    r"(?P<frac>\+|\d(?:/\d+)?)?\s*$"
)


class PriceField(NumberField):
    """Bond price quoted in decimals or 32nds (`99-16+`, `99'165`); `unit` does not apply."""

    def parse(self, raw_val: Any) -> float | None:
        if isinstance(raw_val, str):
            if raw_val.strip().endswith("%"):
                return None
            val = self._parse_32nds(raw_val)
            if val is None:
                val = self.parse_float(raw_val)
        else:
            val = self.parse_float(raw_val)
            if val is not None and val <= 0:
                return None
        return None if val is None else val * self.scale

    @staticmethod
    def _parse_32nds(text: str) -> float | None:
        match = _THIRTY_SECONDS_RE.match(text)
        if match is None or int(match.group("ticks")) >= 32:
            return None
        ticks = float(match.group("ticks"))
        frac = match.group("frac")
        if frac in {"+", "5"}:
            ticks += 0.5
        elif frac and "/" in frac:
            num, den = frac.split("/", 1)
            if int(den) == 0:
                return None
            ticks += int(num) / int(den)
        elif frac:
            ticks += int(frac) / 8.0
        return int(match.group("handle")) + ticks / 32.0
