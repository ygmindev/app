from datetime import datetime

import pytest
from lib_quant.market import (
    DateTimeField,
    IntegerField,
    NumberField,
    NumberUnit,
    PriceField,
    RateField,
    TextField,
)


class TestNumberField:
    @pytest.mark.parametrize(
        ("field", "raw", "expected"),
        [
            (NumberField(name="x"), "1,234.5", 1234.5),
            (NumberField(name="x", unit=NumberUnit.PERCENT), "4.23", 0.0423),
            (NumberField(name="x", unit=NumberUnit.PERCENT), "4.23%", 0.0423),
            (NumberField(name="x", unit=NumberUnit.BPS), "425", 0.0425),
            (NumberField(name="x", scale=1e6), "2.5", 2_500_000.0),
            (NumberField(name="x"), "n/a", None),
            (RateField(name="x"), "4.23%", 0.0423),
            (RateField(name="x"), 0.0423, 0.0423),
            (RateField(name="x"), "425 bps", 0.0425),
            (RateField(name="x"), "4.625", 0.04625),
            (RateField(name="x"), "4 5/8%", 0.04625),
            (RateField(name="x"), "0 1/8", 0.00125),
            (RateField(name="x"), float("nan"), None),
            (RateField(name="x"), "nan", None),
            (NumberField(name="x"), "4 5/8", 4.625),
            (PriceField(name="x"), "99-16", 99.5),
            (PriceField(name="x"), "99-16+", 99.515625),
            (PriceField(name="x"), "99'165", 99.515625),
            (PriceField(name="x"), "99 8/32", 99.25),
            (PriceField(name="x"), "+0.80%", None),
            (PriceField(name="x"), True, None),
        ],
    )
    def test_parse(self, field: NumberField, raw: object, expected: float | None) -> None:
        assert (
            field.parse(raw) == pytest.approx(expected)
            if expected is not None
            else (field.parse(raw) is None)
        )

    def test_integer_and_datetime(self) -> None:
        assert IntegerField(name="n").parse("12") == 12
        assert IntegerField(name="n").parse("1.5") is None
        assert DateTimeField(name="t").parse("2026-12-21T10:30:00") == datetime(
            2026, 12, 21, 10, 30
        )
        assert DateTimeField(name="t").parse("nope") is None

    def test_schema_type(self) -> None:
        assert NumberField(name="x").schema_type == "number"
        assert TextField(name="x", choices=("A", "B")).schema_type == "'A' | 'B'"

    def test_bounds(self) -> None:
        floor = NumberField(name="x", min_value=0.0)
        assert floor.is_out_of_range(-1.0) and not floor.is_out_of_range(1e9)
        cap = NumberField(name="x", max_value=10.0)
        assert cap.is_out_of_range(11.0) and not cap.is_out_of_range(-1e9)
        assert not NumberField(name="x").is_out_of_range(1e12)
        assert RateField(name="r").is_out_of_range(0.30)
        assert not RateField(name="r").is_out_of_range(0.05)
