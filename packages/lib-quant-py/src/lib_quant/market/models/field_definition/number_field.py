import math
import re
from typing import Any, ClassVar

from lib_quant.market.models.field_definition.constants import NumberUnit
from lib_quant.market.models.field_definition.field_definition import FieldDefinition
from lib_shared.core.utils.field.field import Field

_ASSUME_PERCENT_THRESHOLD = 0.25
_CLEAN_NUM_RE = re.compile(r"[-+]?\d+(?:\.\d+)?")
_MIXED_FRAC_RE = re.compile(r"^\s*(?P<whole>\d{1,3})\s+(?P<num>\d{1,2})\s*/\s*(?P<den>\d{1,3})\s*$")
_PLACEHOLDERS: frozenset[str] = frozenset({"", "-", "--", "N/A", "NA", "null", "None"})
_UNIT_FACTOR: dict[NumberUnit, float] = {
    NumberUnit.RAW: 1.0,
    NumberUnit.PERCENT: 0.01,
    NumberUnit.BPS: 0.0001,
}


class NumberField(FieldDefinition):
    type_label: ClassVar[str] = "number"

    unit: NumberUnit = Field(default=NumberUnit.RAW)
    scale: float = Field(default=1.0)
    min_value: float | None = Field(default=None)
    max_value: float | None = Field(default=None)

    def is_out_of_range(self, value: float) -> bool:
        if self.min_value is not None and value < self.min_value:
            return True
        return self.max_value is not None and value > self.max_value

    def parse(self, raw_val: Any) -> float | None:
        is_auto = self.unit == NumberUnit.AUTO
        text = str(raw_val).replace("%", "") if is_auto and isinstance(raw_val, str) else raw_val
        val = self.parse_float(text)
        if val is None:
            return None
        unit = self._detect_unit(str(raw_val), val) if is_auto else self.unit
        return round(val * self.scale * _UNIT_FACTOR[unit], 10)

    @staticmethod
    def parse_mixed_fraction(text: str) -> float | None:
        """`"4 5/8"` -> 4.625; None for anything else."""
        match = _MIXED_FRAC_RE.match(text)
        if match is None or int(match.group("den")) == 0:
            return None
        return int(match.group("whole")) + int(match.group("num")) / int(match.group("den"))

    @classmethod
    def parse_float(cls, raw: Any) -> float | None:
        """The number in `raw`, ignoring `,` / `$` and any surrounding text."""
        if raw is None or isinstance(raw, bool):
            return None
        if isinstance(raw, int | float):
            val = float(raw)
            return val if math.isfinite(val) else None
        text = str(raw).strip().replace(",", "").replace("$", "")
        if text in _PLACEHOLDERS:
            return None
        fraction = cls.parse_mixed_fraction(text)
        if fraction is not None:
            return fraction
        try:
            val = float(text)
            return val if math.isfinite(val) else None
        except ValueError:
            m = _CLEAN_NUM_RE.search(text)
            return float(m.group(0)) if m else None

    @classmethod
    def _detect_unit(cls, text: str, val: float) -> NumberUnit:
        upper = text.strip().upper()
        if "BPS" in upper or upper.endswith("BP"):
            return NumberUnit.BPS
        if (
            "%" in upper
            or abs(val) >= _ASSUME_PERCENT_THRESHOLD
            or cls.parse_mixed_fraction(upper) is not None
        ):
            return NumberUnit.PERCENT
        return NumberUnit.RAW
