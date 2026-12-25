from datetime import date

from lib_quant.datetime.utils.date_parser import DateParser

_DATE = date(2026, 11, 20)


def test_parse_date() -> None:
    assert DateParser.parse_date("Yield to Maturity as of 11/20/2026") == _DATE
    assert DateParser.parse_date("2026-11-20T17:05:00.000-0500") == _DATE
    for bad in (None, "", "--", "N/A", "null", "4.52", "5:05 PM EST"):
        assert DateParser.parse_date(bad) is None


def test_strict_dates_and_latest_column() -> None:
    assert DateParser.parse_strict_date("20-Nov-26") == _DATE
    for bad in ("3M", "Mon", "May", "Yest", "4.52%"):
        assert DateParser.parse_strict_date(bad) is None
    assert DateParser.latest_dated_column(["", "19-Nov-26", "20-Nov-26", "Yest"]) == (2, _DATE)
    assert DateParser.latest_dated_column(["Tenor", "Yest"]) is None


def test_extract_context_date() -> None:
    assert DateParser.extract_context_date("Weather\nUpdated on Nov 20, 2026") == _DATE
    assert DateParser.extract_context_date("20-Nov-26") is None
