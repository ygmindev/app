import datetime
import math
import re
from typing import Any

from dateutil import parser as date_parser

from lib_quant.datetime.constants import DATE_UNIT_ALIASES, DateUnit
from lib_quant.datetime.models.period.period import Period
from lib_quant.market.constants import (
    SofrRateType,
    TreasurySecurityType,
)

_OVERNIGHT_ALIASES: frozenset[str] = frozenset({"ON", "O/N", "OVERNIGHT"})
_BILL_WEEK_TENORS: dict[int, Period] = {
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
_UNIT_FIRST_RE = re.compile(
    rf"(?P<unit>{_UNIT_WORD_PATTERN})[\s_\-]*0?(?P<num>\d{{1,3}})"
)
_SYMBOL_TENOR_RE = re.compile(
    rf"(?:TMUBMUSD|BC_|^US|^UST|^T)0?(?P<num>\d{{1,2}})(?P<unit>{_UNIT_PATTERN})"
    r"T?(?:$|[=_\s])"
)
_PROSE_TENOR_RE = re.compile(
    rf"(?:^|\b)0?(?P<num>\d{{1,3}})\s*[-_]?\s*(?P<unit>{_UNIT_PATTERN})(?:\b|$)"
)

_CLEAN_NUM_RE = re.compile(r"[-+]?\d+(?:\.\d+)?")
_THIRTY_SECONDS_RE = re.compile(
    r"^\s*(?P<handle>\d{2,3})\s*[-':]\s*(?P<ticks>\d{1,2})"
    r"(?P<frac>\+|\d(?:/\d+)?)?\s*$"
)
_MIXED_FRAC_RE = re.compile(
    r"^\s*(?P<whole>\d{1,3})\s+(?P<num>\d{1,2})\s*/\s*(?P<den>\d{1,3})\s*$"
)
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

class FinancialParser:
    """Deterministic financial string parser for tenors, 32nds prices, rates & dates."""

    @classmethod
    def as_tenor_label(cls, value: str | Period) -> str:
        """Normalise a tenor given as a ``Period`` or a raw string into its label."""
        if isinstance(value, Period):
            return value.label
        label = cls.parse_tenor(value)
        if label is None:
            raise ValueError(f"Unrecognised tenor: {value!r}")
        return label

    @classmethod
    def parse_tenor(cls, raw: Any) -> str | None:
        period = cls.parse_tenor_period(raw)
        return period.label if period is not None else None

    @classmethod
    def parse_tenor_period(cls, raw: Any) -> Period | None:
        """Leniently find a tenor in labels, prose, or vendor symbols."""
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
            return cls._period_from_num_unit(
                int(unit_first.group("num")), unit_first.group("unit")
            )

        match = _SYMBOL_TENOR_RE.search(upper) or _PROSE_TENOR_RE.search(upper)
        if match is None:
            return None
        return cls._period_from_num_unit(int(match.group("num")), match.group("unit"))

    @staticmethod
    def _period_from_num_unit(num: int, unit: str) -> Period:
        if (
            DATE_UNIT_ALIASES[unit.upper()] == DateUnit.WEEK
            and num in _BILL_WEEK_TENORS
        ):
            return _BILL_WEEK_TENORS[num]
        return Period.from_label(f"{num}{unit}")

    @classmethod
    def tenor_to_period(cls, tenor: str | Period | None) -> Period | None:
        if tenor is None:
            return None
        if isinstance(tenor, Period):
            return tenor
        return cls.parse_tenor_period(tenor)

    @classmethod
    def infer_treasury_security_type(
        cls,
        tenor: str | None,
        raw_label: str | None = None,
        coupon: float | None = None,
    ) -> TreasurySecurityType:
        if raw_label:
            upper = raw_label.upper()
            if "TIPS" in upper or "INFLATION" in upper:
                return TreasurySecurityType.TIPS
            if "FRN" in upper or "FLOATING" in upper:
                return TreasurySecurityType.FRN
            if "BILL" in upper or "TBILL" in upper or "T-BILL" in upper:
                return TreasurySecurityType.BILL
            if "NOTE" in upper or "T-NOTE" in upper:
                return TreasurySecurityType.NOTE
            if "BOND" in upper and ("20" in upper or "30" in upper or "LONG" in upper):
                return TreasurySecurityType.BOND

        period = cls.tenor_to_period(tenor) if tenor else None
        if period is not None:
            years = period / Period(years=1)
            if years <= 1.05:
                return TreasurySecurityType.BILL
            if years <= 10.5:
                return TreasurySecurityType.NOTE
            return TreasurySecurityType.BOND

        if coupon is not None and coupon == 0.0:
            return TreasurySecurityType.BILL
        return TreasurySecurityType.NOTE

    @classmethod
    def parse_sofr_rate_type(cls, raw: Any) -> SofrRateType | None:
        if raw is None:
            return None
        upper = str(raw).strip().upper()
        if not upper:
            return None
        for member in SofrRateType:
            if upper == member.value:
                return member
        if "INDEX" in upper:
            return None
        if "30" in upper and ("AVG" in upper or "AVERAGE" in upper or "DAY" in upper):
            return SofrRateType.AVG_30D
        if "90" in upper and ("AVG" in upper or "AVERAGE" in upper or "DAY" in upper):
            return SofrRateType.AVG_90D
        if "180" in upper and ("AVG" in upper or "AVERAGE" in upper or "DAY" in upper):
            return SofrRateType.AVG_180D
        if "TERM" in upper:
            if "1M" in upper or "1 MONTH" in upper or "1-MONTH" in upper:
                return SofrRateType.TERM_1M
            if "3M" in upper or "3 MONTH" in upper or "3-MONTH" in upper:
                return SofrRateType.TERM_3M
            if "6M" in upper or "6 MONTH" in upper or "6-MONTH" in upper:
                return SofrRateType.TERM_6M
            if "12M" in upper or "1Y" in upper or "12 MONTH" in upper:
                return SofrRateType.TERM_12M
        if upper in {"SOFR", "DAILY SOFR", "OVERNIGHT SOFR", "SECURED OVERNIGHT"}:
            return SofrRateType.OVERNIGHT
        if "SOFR" in upper and "AVG" not in upper and "TERM" not in upper:
            return SofrRateType.OVERNIGHT
        return None

    @classmethod
    def parse_price(cls, raw: Any) -> float | None:
        """Parse clean bond price (decimal or 32nds like '99-16+' / '99\\'165')."""
        if raw is None or isinstance(raw, bool):
            return None
        if isinstance(raw, int | float):
            val = float(raw)
            return val if math.isfinite(val) and val > 0 else None

        text = str(raw).strip().replace(",", "").replace("$", "")
        if not text or text in {"-", "--", "N/A", "NA", "null", "None"}:
            return None

        if text.endswith("%"):
            return None

        m32 = _THIRTY_SECONDS_RE.match(text)
        if m32:
            handle = int(m32.group("handle"))
            ticks = int(m32.group("ticks"))
            frac_raw = m32.group("frac")
            extra_ticks = 0.0
            if frac_raw == "+":
                extra_ticks = 0.5
            elif frac_raw and "/" in frac_raw:
                num_s, den_s = frac_raw.split("/", 1)
                extra_ticks = float(num_s) / float(den_s)
            elif frac_raw and frac_raw.isdigit():
                d = int(frac_raw)
                extra_ticks = 0.5 if d == 5 else d / 8.0
            if 0 <= ticks < 32:
                return handle + (ticks + extra_ticks) / 32.0

        mfrac = _MIXED_FRAC_RE.match(text)
        if mfrac:
            whole = float(mfrac.group("whole"))
            num = float(mfrac.group("num"))
            den = float(mfrac.group("den"))
            if den != 0:
                return whole + num / den

        try:
            return float(text)
        except ValueError:
            m = _CLEAN_NUM_RE.search(text)
            if m:
                return float(m.group(0))
        return None

    @classmethod
    def parse_rate(
        cls,
        raw: Any,
        *,
        assume_percent_threshold: float = 0.25,
    ) -> float | None:
        """
        Parse yield, coupon, or interest rate into decimal form ('4.25%' -> 0.0425).

        Handles:
        - Explicit '%': '4.23%' -> 0.0423, '0.05%' -> 0.0005
        - Explicit 'bps'/'bp': '425 bps' -> 0.0425
        - Mixed fractions: '4 5/8' or '4 1/2%' -> 0.04625 / 0.045
        - Unlabeled numbers: abs(x) >= assume_percent_threshold (default 0.25)
          is divided by 100.0; values like 0.0425 stay 0.0425; 0.0 -> 0.0.
        """
        if raw is None or isinstance(raw, bool):
            return None
        if isinstance(raw, int | float):
            val = float(raw)
            if not math.isfinite(val):
                return None
            if val == 0.0:
                return 0.0
            if abs(val) >= assume_percent_threshold:
                return round(val / 100.0, 10)
            return round(val, 10)

        text = str(raw).strip().replace(",", "")
        if not text or text in {"-", "--", "N/A", "NA", "null", "None"}:
            return None

        upper = text.upper()
        if "BPS" in upper or upper.endswith("BP"):
            m = _CLEAN_NUM_RE.search(text)
            return round(float(m.group(0)) / 10_000.0, 10) if m else None

        is_explicit_pct = "%" in text
        cleaned = text.replace("%", "").strip()

        mfrac = _MIXED_FRAC_RE.match(cleaned)
        if mfrac:
            den = float(mfrac.group("den"))
            if den != 0:
                val = float(mfrac.group("whole")) + (float(mfrac.group("num")) / den)
                return round(val / 100.0, 10)

        try:
            val = float(cleaned)
        except ValueError:
            m = _CLEAN_NUM_RE.search(cleaned)
            if not m:
                return None
            val = float(m.group(0))

        if val == 0.0:
            return 0.0
        if is_explicit_pct or abs(val) >= assume_percent_threshold:
            return round(val / 100.0, 10)
        return round(val, 10)

    @classmethod
    def parse_float(cls, raw: Any) -> float | None:
        if raw is None or isinstance(raw, bool):
            return None
        if isinstance(raw, int | float):
            val = float(raw)
            return val if math.isfinite(val) else None
        text = str(raw).strip().replace(",", "").replace("$", "")
        if not text or text in {"-", "--", "N/A", "NA", "null", "None"}:
            return None
        try:
            return float(text)
        except ValueError:
            m = _CLEAN_NUM_RE.search(text)
            return float(m.group(0)) if m else None

    @classmethod
    def parse_date(
        cls,
        raw: Any,
        *,
        reference_year: int | None = None,
    ) -> datetime.date | None:
        if raw is None:
            return None
        if isinstance(raw, datetime.datetime):
            return raw.date()
        if isinstance(raw, datetime.date):
            return raw

        text = str(raw).strip()
        if not text or text in {"-", "--", "N/A", "NA", "null", "None"}:
            return None

        as_of_match = _AS_OF_DATE_RE.search(text)
        if as_of_match:
            text = as_of_match.group("dt")

        if re.match(r"^\d{1,2}:\d{2}(?::\d{2})?\s*(?:AM|PM)?", text, re.I):
            return None

        if re.match(r"^[-+]?\d+(?:\.\d+)?$", text):
            return None

        iso_match = re.match(r"^(\d{4})-(\d{2})-(\d{2})", text)
        if iso_match:
            try:
                return datetime.date(
                    int(iso_match.group(1)),
                    int(iso_match.group(2)),
                    int(iso_match.group(3)),
                )
            except ValueError:
                return None

        default_year = reference_year or datetime.date.today().year
        default_dt = datetime.datetime(default_year, 1, 1)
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
