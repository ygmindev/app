import re
from datetime import date
from typing import Any

from lib_quant.datetime.constants import Frequency
from lib_quant.datetime.utils.date_parser.date_parser import DateParser
from lib_quant.market.constants import ValidationSeverity
from lib_quant.market.models.field_definition import (
    AS_OF_DATE_FIELD,
    FieldDefinition,
    KeyField,
    NumberField,
)
from lib_quant.market.models.market_record.market_record import MarketRecord
from lib_quant.market.models.provenance.provenance import (
    FieldProvenance,
    ValidationIssue,
)
from lib_shared.core.utils.base_model.base_model import BaseModel
from lib_shared.core.utils.field.field import Field


class Dataset(BaseModel):
    domain: str
    description: str = Field(default="")
    fields: tuple[FieldDefinition, ...] = Field(default=())
    target_keys: list[str] = Field(default_factory=list)
    frequency: Frequency = Field(default=Frequency.DAILY)
    max_age_days: int = Field(default=7)

    discrepancy_tolerance: float = Field(default=0.0025)
    excluded_keywords: tuple[str, ...] = Field(default=())
    meta_keywords: tuple[str, ...] = Field(
        default=(
            "price",
            "yield",
            "coupon",
            "maturity",
            "quote",
            "ticker",
            "isin",
            "cusip",
            "date",
            "time",
            "change",
        ),
        description="Substrings of the HTML `<meta>` tag names worth extracting from.",
    )

    @property
    def index(self) -> tuple[str, ...]:
        """Fields that identify one record: its date and its key."""
        return (AS_OF_DATE_FIELD.name, self.key_field)

    @property
    def all_fields(self) -> tuple[FieldDefinition, ...]:
        """Ordered `FieldDefinition`s: `KeyField`(s) first, then value fields, then `as_of_date`."""
        keys = [f for f in self.fields if isinstance(f, KeyField)]
        others = [f for f in self.fields if not isinstance(f, KeyField)]
        has_as_of = any(f.name == "as_of_date" for f in self.fields)
        tail = () if has_as_of else (AS_OF_DATE_FIELD,)
        return (*keys, *others, *tail)

    @property
    def key_field(self) -> str:
        return next(
            (f.name for f in self.all_fields if isinstance(f, KeyField)),
            "record_key",
        )

    @property
    def required_fields(self) -> tuple[str, ...]:
        return tuple(f.name for f in self.all_fields if f.required)

    @property
    def primary_field(self) -> str:
        """Headline quote field (fills unlabeled value columns)."""
        return next(iter(self.required_fields), "rate")

    @property
    def mergeable_fields(self) -> tuple[str, ...]:
        return tuple(f.name for f in self.all_fields if not isinstance(f, KeyField))

    @property
    def stored_fields(self) -> tuple[str, ...]:
        return tuple(f for f in self.mergeable_fields if f != "as_of_date")

    @property
    def field_synonyms(self) -> dict[str, tuple[str, ...]]:
        """
        Map canonical field names -> lowercase header/JSON-key synonyms,
        ordered with the key field first. The canonical name itself always matches.
        """
        return {f.name: f.synonyms for f in self.all_fields}

    def is_context_relevant(self, text: Any) -> bool:
        """False when a block title or row label names a product outside this dataset."""
        if text is None:
            return True
        label = str(text)
        return not any(
            re.search(rf"\b{re.escape(keyword)}", label, re.IGNORECASE)
            for keyword in self.excluded_keywords
        )

    @property
    def signal_keywords(self) -> tuple[str, ...]:
        """Domain keywords used by DocumentDistiller to rank semantic blocks."""
        raise NotImplementedError

    @property
    def llm_schema_description(self) -> str:
        """Auto-generated extraction schema derived directly from `self.all_fields`."""
        header = f"Extract {self.description or self.domain}."
        if self.excluded_keywords:
            header += f" Ignore items matching: {', '.join(self.excluded_keywords)}."
        header += " Each item in `records` MUST contain:"

        lines = [header]
        for field in self.all_fields:
            req = "required" if field.required or isinstance(field, KeyField) else "optional"
            desc = f": {field.description}" if field.description else ""
            lines.append(f"- `{field.name}` ({req}, {field.schema_type}){desc}")

        lines.append(
            "- `raw_evidence` (required, str): exact verbatim substring from the input "
            "proving the extracted values."
        )
        return "\n".join(lines)

    def normalize_key(self, raw_key: Any) -> str | None:
        raise NotImplementedError

    def is_row_label(self, label: str) -> bool:
        """True when a table row holding only `label` is a data row, not a section title."""
        return self.normalize_key(label) is not None

    def build_and_validate(
        self,
        raw_item: dict[str, Any],
        *,
        source_name: str,
        source_url: str,
        context_date: Any = None,
    ) -> MarketRecord | None:
        """
        Deterministically parse a raw dict into a `MarketRecord`, attach per-field
        `FieldProvenance`, and run domain/bounds validation checks.
        """
        key = self._record_key(raw_item)
        if key is None:
            return None

        values, as_of_date, prov, issues = self._parse_market_fields(
            raw_item,
            source_name=source_name,
            source_url=source_url,
            context_date=context_date,
        )
        if all(values.get(f) is None for f in self.required_fields) and not issues:
            return None

        return MarketRecord(
            record_key=key,
            as_of_date=as_of_date,
            values={k: v for k, v in values.items() if v is not None},
            primary_source=source_name,
            field_provenance=prov,
            issues=issues,
        )

    def primary_metric(self, record: MarketRecord) -> float | None:
        val = record.get(self.primary_field)
        return float(val) if isinstance(val, int | float) else None

    def is_record_valid(self, record: MarketRecord) -> bool:
        """
        Error-free, with every required field and an `as_of_date`: a quote that
        can't be placed on a day can't go into a daily history.
        """
        if record.as_of_date is None:
            return False
        has_error = any(issue.severity == ValidationSeverity.ERROR for issue in record.issues)
        if has_error:
            return False
        return len(record.missing_fields(self.required_fields)) == 0

    def _extract_raw_key(self, raw_item: dict[str, Any]) -> Any:
        candidates = (
            self.key_field,
            "record_key",
            *self.field_synonyms.get(self.key_field, ()),
        )
        for cand in dict.fromkeys(candidates):
            val = raw_item.get(cand)
            if val is not None and val != "":
                return val
        return None

    def _record_key(self, raw_item: dict[str, Any]) -> str | None:
        """The normalized, relevant, targeted record key of `raw_item`, else None."""
        raw_key = self._extract_raw_key(raw_item)
        if not self.is_context_relevant(raw_key):
            return None
        key = self.normalize_key(raw_key)
        if not key or (self.target_keys and key not in self.target_keys):
            return None
        return key

    def _parse_market_fields(
        self,
        raw_item: dict[str, Any],
        *,
        source_name: str,
        source_url: str,
        context_date: Any = None,
    ) -> tuple[dict[str, Any], date | None, dict[str, FieldProvenance], list[ValidationIssue]]:
        """
        Parse value `FieldDefinition`s on `self.all_fields`, enforce numeric
        `min_value` / `max_value`, fall back `as_of_date` to `context_date`, and populate
        `FieldProvenance`.
        """
        values: dict[str, Any] = {}
        as_of_date: date | None = None
        prov: dict[str, FieldProvenance] = {}
        issues: list[ValidationIssue] = []

        def _track(fname: str, raw_val: Any) -> None:
            if raw_val is not None:
                prov[fname] = FieldProvenance(
                    source_name=source_name,
                    source_url=source_url,
                    raw_value=str(raw_val),
                )

        for field in self.all_fields:
            if isinstance(field, KeyField):
                continue
            fname = field.name
            raw_val = raw_item.get(fname)
            parsed = field.parse(raw_val)

            if isinstance(parsed, int | float) and not isinstance(parsed, bool):
                if isinstance(field, NumberField) and field.is_out_of_range(parsed):
                    issues.append(
                        ValidationIssue(
                            field_name=fname,
                            severity=(
                                ValidationSeverity.ERROR
                                if field.required
                                else ValidationSeverity.WARNING
                            ),
                            code=f"{fname.upper()}_OUT_OF_RANGE",
                            message=f"Implausible {self.domain} {fname}={parsed}",
                        )
                    )
                    parsed = None
                else:
                    _track(fname, raw_val)
            elif fname == "as_of_date":
                if parsed is not None:
                    _track(fname, raw_val)
                elif context_date is not None:
                    parsed = DateParser.parse_date(context_date)
                    if parsed is not None:
                        _track(fname, context_date)
                as_of_date = parsed
                continue
            elif parsed is not None:
                _track(fname, raw_val)

            values[fname] = parsed

        return values, as_of_date, prov, issues
