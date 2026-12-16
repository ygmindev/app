from datetime import date
from typing import Any, Generic, TypeVar

import pandas as pd
from lib_shared.core.utils.base_model.base_model import BaseModel
from lib_shared.core.utils.field.field import Field
from pydantic import SerializeAsAny

from lib_quant.datetime.models.period.period import Period
from lib_quant.market.constants import MarketDomain
from lib_quant.market.models.market_record.base_market_record import BaseMarketRecord
from lib_quant.market.models.observation.market_observation import MarketObservation
from lib_quant.market.models.provenance.provenance import ValidationIssue

TRecord = TypeVar("TRecord", bound=BaseMarketRecord)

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

    domain: MarketDomain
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

class ResolvedMarket(BaseModel, Generic[TRecord]):
    """
    The final, decided view of a collection: one chosen value per key and field
    (`rows`), typed records built from them, and every discrepancy flagged.
    """

    domain: MarketDomain
    rows: list[ResolvedObservation] = Field(default_factory=list)
    records: list[SerializeAsAny[TRecord]] = Field(default_factory=list)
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

    def get(self, key: str | Period) -> TRecord | None:
        label = key.label if isinstance(key, Period) else key
        return next((rec for rec in self.records if rec.record_key == label), None)

    @property
    def df(self) -> pd.DataFrame:
        """Typed records, one row per instrument."""
        rows = [rec.to_db_dict(include_provenance=False) for rec in self.records]
        return pd.DataFrame(rows)

    @property
    def resolved_df(self) -> pd.DataFrame:
        """The decision table: one row per key and field, with discrepancy flags."""
        return pd.DataFrame([row.to_row() for row in self.rows])

    @property
    def observations_df(self) -> pd.DataFrame:
        """Every collected observation, marking the ones that were chosen."""
        chosen = {row.selected.identity for row in self.rows}
        frame = pd.DataFrame([obs.model_dump(mode="json") for obs in self.observations])
        if frame.empty:
            return frame
        frame["is_selected"] = [obs.identity in chosen for obs in self.observations]
        return frame
