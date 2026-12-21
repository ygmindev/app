from enum import StrEnum


class NumberUnit(StrEnum):
    """How a source quotes a number; parsed values are always stored in canonical units."""

    RAW = "RAW"
    PERCENT = "PERCENT"
    BPS = "BPS"
    AUTO = "AUTO"
