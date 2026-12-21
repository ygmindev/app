from datetime import date
from typing import Any

from lib_ai.data.table_data import TableData
from lib_quant.datetime.models.period.period import Period
from lib_quant.market.models.market_record.market_record import MarketRecord
from lib_quant.market.models.observation.market_observation import MarketObservation
from lib_quant.market.models.provenance.provenance import ValidationIssue
from lib_shared.core.utils.base_model.base_model import BaseModel
from lib_shared.core.utils.field.field import Field


def _rows_to_table(rows: list[dict[str, Any]]) -> TableData:
    if not rows:
        return TableData.from_dict({})
    keys = list(dict.fromkeys(k for row in rows for k in row))
    return TableData.from_dict({k: [row.get(k) for row in rows] for k in keys})


class ResolvedAlternative(BaseModel):
    """A value another source reported for the same key and field."""

    source: str
    source_rank: int
    as_of_date: date
    value: float | None = Field(default=None)
    value_text: str | None = Field(default=None)

    def describe(self) -> str:
        shown = self.value if self.value is not None else self.value_text
        return f"{self.source}={shown}@{self.as_of_date.isoformat()}"


class ResolvedObservation(BaseModel):
    """The chosen value for one key and field, with how it was chosen."""

    domain: str
    record_key: str
    field_name: str
    as_of_date: date
    value: float | None = Field(default=None)
    value_text: str | None = Field(default=None)
    source: str
    source_rank: int
    selection_reason: str
    n_candidates: int
    n_agreeing: int
    max_abs_diff: float | None = Field(default=None)
    has_discrepancy: bool = Field(default=False)
    has_as_of_mismatch: bool = Field(default=False)
    alternatives: list[ResolvedAlternative] = Field(default_factory=list)
    selected: MarketObservation

    def to_row(self) -> dict[str, Any]:
        return {
            "domain": self.domain,
            "record_key": self.record_key,
            "field_name": self.field_name,
            "as_of_date": self.as_of_date,
            "value": self.value,
            "value_text": self.value_text,
            "source": self.source,
            "source_rank": self.source_rank,
            "selection_reason": self.selection_reason,
            "n_candidates": self.n_candidates,
            "n_agreeing": self.n_agreeing,
            "max_abs_diff": self.max_abs_diff,
            "has_discrepancy": self.has_discrepancy,
            "has_as_of_mismatch": self.has_as_of_mismatch,
            "alternatives": "; ".join(a.describe() for a in self.alternatives),
        }


class ResolvedMarket(BaseModel):
    """
    The final, decided view of a collection: one chosen value per key and field
    (`rows`), records built from them, and every discrepancy flagged.
    """

    domain: str
    rows: list[ResolvedObservation] = Field(default_factory=list)
    records: list[MarketRecord] = Field(default_factory=list)
    observations: list[MarketObservation] = Field(default_factory=list)
    target_keys: list[str] = Field(default_factory=list)
    missing_keys: list[str] = Field(default_factory=list)
    incomplete_keys: list[str] = Field(default_factory=list)
    issues: list[ValidationIssue] = Field(default_factory=list)

    @property
    def is_fully_complete(self) -> bool:
        return not self.missing_keys and not self.incomplete_keys

    @property
    def has_discrepancies(self) -> bool:
        return any(row.has_discrepancy for row in self.rows)

    def get(self, key: str | Period) -> MarketRecord | None:
        label = key.label if isinstance(key, Period) else key
        return next((rec for rec in self.records if rec.record_key == label), None)

    @property
    def table(self) -> TableData:
        """Records, one row per instrument."""
        return _rows_to_table(
            [
                {
                    "record_key": rec.record_key,
                    "as_of_date": rec.as_of_date,
                    **rec.values,
                    "primary_source": rec.primary_source,
                }
                for rec in self.records
            ]
        )

    @property
    def resolved_table(self) -> TableData:
        """The decision table: one row per key and field, with discrepancy flags."""
        return _rows_to_table([row.to_row() for row in self.rows])

    @property
    def observations_table(self) -> TableData:
        """Every collected observation, marking the ones that were chosen."""
        chosen = {row.selected.identity for row in self.rows}
        return _rows_to_table(
            [
                {**obs.model_dump(mode="json"), "is_selected": obs.identity in chosen}
                for obs in self.observations
            ]
        )
