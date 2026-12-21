from collections.abc import Sequence
from datetime import date
from typing import Any, Self

from lib_quant.market.constants import ValidationSeverity
from lib_quant.market.models.provenance.provenance import (
    FieldProvenance,
    ValidationIssue,
)
from lib_shared.core.utils.base_model.base_model import BaseModel
from lib_shared.core.utils.field.field import Field


class MarketRecord(BaseModel):
    """
    Domain-agnostic collected market record keyed by `(record_key, as_of_date)`.

    Parsed field values live in `values` (accessible via `record[field]` or
    `record.get(field)`) alongside per-field `FieldProvenance`, matching
    `MarketObservation` storage without requiring per-domain record subclasses.
    """

    record_key: str
    as_of_date: date | None = Field(default=None)
    values: dict[str, Any] = Field(default_factory=dict)
    primary_source: str | None = Field(default=None)
    field_provenance: dict[str, FieldProvenance] = Field(default_factory=dict)
    issues: list[ValidationIssue] = Field(default_factory=list)

    def get(self, field_name: str, default: Any = None) -> Any:
        if field_name == "record_key":
            return self.record_key
        if field_name == "as_of_date":
            return self.as_of_date
        return self.values.get(field_name, default)

    def __getitem__(self, field_name: str) -> Any:
        return self.get(field_name)

    def missing_fields(self, target_fields: Sequence[str]) -> list[str]:
        return [fname for fname in target_fields if self.get(fname) is None]

    def is_fresher_than(self, other: Self) -> bool:
        """True when both records are dated and this one is dated strictly later."""
        return (
            self.as_of_date is not None
            and other.as_of_date is not None
            and self.as_of_date > other.as_of_date
        )

    def merge_missing_from(
        self,
        other: Self,
        *,
        fields: Sequence[str] | None = None,
    ) -> tuple[Self, list[str]]:
        """
        Fill missing fields on `self` using non-None values from `other` when both
        share the same `as_of_date` (or one side is undated), preserving provenance.
        """
        if (
            self.as_of_date is not None
            and other.as_of_date is not None
            and self.as_of_date != other.as_of_date
        ):
            return self, []

        candidate_fields = (
            fields
            if fields is not None
            else tuple(dict.fromkeys((*other.values.keys(), "as_of_date")))
        )
        new_as_of = self.as_of_date
        val_updates = dict(self.values)
        prov_updates = dict(self.field_provenance)
        filled: list[str] = []

        for fname in candidate_fields:
            cur_val = self.get(fname)
            new_val = other.get(fname)
            if cur_val is None and new_val is not None:
                if fname == "as_of_date":
                    new_as_of = new_val
                else:
                    val_updates[fname] = new_val
                if fname in other.field_provenance:
                    prov_updates[fname] = other.field_provenance[fname]
                filled.append(fname)

        if not filled:
            return self, filled

        return (
            self.clone(
                as_of_date=new_as_of,
                values=val_updates,
                field_provenance=prov_updates,
                issues=[*self.issues, *other.issues],
            ),
            filled,
        )


def mixed_as_of_dates_issue(
    records: Sequence[MarketRecord],
) -> ValidationIssue | None:
    """Warn when records in a collection span multiple as-of dates."""
    keys_by_date: dict[str, list[str]] = {}
    for rec in records:
        if rec.as_of_date is not None:
            keys_by_date.setdefault(rec.as_of_date.isoformat(), []).append(rec.record_key)
    if len(keys_by_date) <= 1:
        return None
    detail = "; ".join(f"{dt}: {', '.join(keys)}" for dt, keys in sorted(keys_by_date.items()))
    return ValidationIssue(
        field_name="as_of_date",
        severity=ValidationSeverity.WARNING,
        code="MIXED_AS_OF_DATES",
        message=f"Records span multiple as-of dates ({detail})",
    )
