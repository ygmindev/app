from collections.abc import Sequence
from datetime import date
from typing import Any, ClassVar, Self

from lib_quant.market.constants import ValidationSeverity
from lib_quant.market.models.provenance.provenance import (
    FieldProvenance,
    ValidationIssue,
)
from lib_shared.core.utils.base_model.base_model import BaseModel
from lib_shared.core.utils.field.field import Field


class BaseMarketRecord(BaseModel):
    """
    Canonical base class for all collected market data records.

    Tracks field-level provenance so downstream consumers and database loaders know
    exactly which source, URL, and extraction tier produced every single field.
    """

    MERGEABLE_FIELDS: ClassVar[tuple[str, ...]] = ("as_of_date",)
    TIME_VARYING_FIELDS: ClassVar[tuple[str, ...]] = ()

    record_key: str
    as_of_date: date | None = Field(default=None)
    primary_source: str | None = Field(default=None)
    field_provenance: dict[str, FieldProvenance] = Field(default_factory=dict)
    issues: list[ValidationIssue] = Field(default_factory=list)

    def missing_fields(self, target_fields: tuple[str, ...] | list[str]) -> list[str]:
        missing: list[str] = []
        for fname in target_fields:
            if getattr(self, fname, None) is None:
                missing.append(fname)
        return missing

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
        fields: tuple[str, ...] | None = None,
    ) -> tuple[Self, list[str]]:
        """
        Fill None fields on self using non-None fields from a fallback record,
        preserving provenance for both existing and newly filled fields. Fields in
        `TIME_VARYING_FIELDS` are skipped when both records carry different
        `as_of_date`s.
        """
        candidate_fields = fields or self.MERGEABLE_FIELDS
        updates: dict[str, Any] = {}
        prov_updates = dict(self.field_provenance)
        filled: list[str] = []
        dated_differently = (
            self.as_of_date is not None
            and other.as_of_date is not None
            and self.as_of_date != other.as_of_date
        )

        for fname in candidate_fields:
            if dated_differently and fname in self.TIME_VARYING_FIELDS:
                continue
            cur_val = getattr(self, fname, None)
            new_val = getattr(other, fname, None)
            if cur_val is None and new_val is not None:
                updates[fname] = new_val
                if fname in other.field_provenance:
                    prov_updates[fname] = other.field_provenance[fname]
                filled.append(fname)

        if not updates:
            return self, filled

        updates["field_provenance"] = prov_updates
        updates["issues"] = [*self.issues, *other.issues]
        return self.clone(**updates), filled

    def to_db_dict(self, *, include_provenance: bool = True) -> dict[str, Any]:
        exclude: set[str] = set()
        if not include_provenance:
            exclude.update({"field_provenance", "issues"})
        return self.model_dump(mode="json", exclude=exclude or None)


def mixed_as_of_dates_issue(
    records: Sequence[BaseMarketRecord],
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
