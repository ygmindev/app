import datetime
import re
from typing import Any

from dateutil import parser as date_parser

_AS_OF_DATE_RE = re.compile(
    r"(?:as\s+of|updated(?:\s+on)?|effective(?:\s+date)?|price\s+date|date)"
    r"\s*[:\-]?\s*"
    r"(?P<dt>"
    r"\d{4}-\d{1,2}-\d{1,2}"
    r"|\d{1,2}/\d{1,2}/\d{2,4}"
    r"|[A-Za-z]{3,9}\.?\s+\d{1,2},?\s+\d{2,4}"
    r"|\d{1,2}\s+[A-Za-z]{3,9}\.?\s+\d{2,4}"
    r")",
    re.IGNORECASE,
)
_STRICT_DATE_RE = re.compile(
    r"^(?:\d{4}-\d{1,2}-\d{1,2}"
    r"|\d{1,2}/\d{1,2}/\d{2,4}"
    r"|\d{1,2}[-\s][A-Za-z]{3,9}\.?[-\s,]+\d{2,4}"
    r"|[A-Za-z]{3,9}\.?\s+\d{1,2},?\s+\d{2,4})$"
)


class DateParser:
    @classmethod
    def parse_date(cls, raw: Any) -> datetime.date | None:
        if raw is None:
            return None
        if isinstance(raw, datetime.datetime):
            return raw.date()
        if isinstance(raw, datetime.date):
            return raw

        text = str(raw).strip()
        as_of_match = _AS_OF_DATE_RE.search(text)
        if as_of_match:
            text = as_of_match.group("dt")

        if re.match(r"^\d{1,2}:\d{2}(?::\d{2})?\s*(?:AM|PM)?", text, re.I):
            return None

        if re.match(r"^[-+]?\d+(?:\.\d+)?$", text):
            return None

        iso_match = re.match(r"\d{4}-\d{2}-\d{2}", text)
        if iso_match:
            try:
                return datetime.date.fromisoformat(iso_match.group())
            except ValueError:
                return None

        default_dt = datetime.datetime(datetime.date.today().year, 1, 1)
        try:
            parsed = date_parser.parse(text, default=default_dt, fuzzy=False)
            if 1990 <= parsed.year <= 2100:
                return parsed.date()
        except (ValueError, OverflowError, TypeError):
            return None
        return None

    @classmethod
    def parse_strict_date(cls, raw: Any) -> datetime.date | None:
        """Like `parse_date`, but only for text that is wholly an explicit date.

        Table headers such as "3M", "Mon" or "May" are dates to dateutil; this
        rejects them.
        """
        if raw is None:
            return None
        text = str(raw).strip()
        if not _STRICT_DATE_RE.match(text):
            return None
        return cls.parse_date(text)

    @classmethod
    def latest_dated_column(
        cls,
        headers: list[str],
    ) -> tuple[int, datetime.date] | None:
        """Index and date of the most recent column headed by a calendar date."""
        dated = [
            (idx, dt)
            for idx, header in enumerate(headers)
            if (dt := cls.parse_strict_date(header)) is not None
        ]
        if not dated:
            return None
        return max(dated, key=lambda item: item[1])

    @classmethod
    def extract_context_date(cls, text: str) -> datetime.date | None:
        if not text:
            return None
        for m in _AS_OF_DATE_RE.finditer(text):
            dt = cls.parse_date(m.group("dt"))
            if dt is not None:
                return dt
        return None
