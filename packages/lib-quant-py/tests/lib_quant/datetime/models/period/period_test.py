import pytest
from lib_quant.datetime.models.period.period import Period
from pydantic import ValidationError


def test_equality_hashing_and_immutability() -> None:
    assert Period(years=1) == Period(months=12) == Period(quarters=2, months=6)
    assert Period(weeks=1) == Period(days=7)
    assert Period() == Period(days=0)
    assert Period(years=1) != Period(months=11)
    assert Period(years=1) != "1Y"
    assert len({Period(years=2), Period(months=24), Period(quarters=8)}) == 1
    assert hash(Period(years=1)) == hash(Period(months=12))

    with pytest.raises(ValidationError):
        Period(months=3).months = 6  # ty: ignore[invalid-assignment]


@pytest.mark.parametrize(
    ("period", "label"),
    [
        (Period(months=3), "3M"),
        (Period(quarters=2), "6M"),
        (Period(months=12), "1Y"),
        (Period(months=18), "18M"),
        (Period(days=7), "1W"),
        (Period(days=1), "1D"),
    ],
)
def test_label_is_canonical(period: Period, label: str) -> None:
    assert period.label == label


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("3M", Period(months=3)),
        ("10Y", Period(years=10)),
        ("2 Weeks", Period(weeks=2)),
        ("30-Year", Period(years=30)),
        ("1Q", Period(months=3)),
        ("1.5Y", Period(months=18)),
    ],
)
def test_from_label_roundtrip(text: str, expected: Period) -> None:
    assert Period.from_label(text) == expected
    assert Period.from_label(expected.label) == expected


@pytest.mark.parametrize("text", ["", "M", "10", "3 Fortnights", "about 3M"])
def test_from_label_rejects_invalid(text: str) -> None:
    with pytest.raises(ValueError):
        Period.from_label(text)
