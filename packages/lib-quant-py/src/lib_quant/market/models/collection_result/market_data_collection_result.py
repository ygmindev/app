from datetime import UTC, datetime
from typing import Any, Generic, TypeVar

import pandas as pd
from lib_shared.core.utils.base_model.base_model import BaseModel
from lib_shared.core.utils.field.field import Field
from pydantic import SerializeAsAny

from lib_quant.datetime.models.period.period import Period
from lib_quant.market.constants import MarketDomain
from lib_quant.market.models.market_record.base_market_record import BaseMarketRecord
from lib_quant.market.models.provenance.provenance import (
    SourceAttemptTrace,
    ValidationIssue,
)

TRecord = TypeVar("TRecord", bound=BaseMarketRecord)


class MarketDataCollectionResult(BaseModel, Generic[TRecord]):
    """
    Structured, database-ready output of one `MarketDataCollectionAgent` run (over
    API reads and/or scraped pages), carrying canonical records, completeness
    diagnostics, and full audit traces.
    """

    domain: MarketDomain
    records: list[SerializeAsAny[TRecord]] = Field(default_factory=list)
    target_keys: list[str] = Field(default_factory=list)
    missing_keys: list[str] = Field(default_factory=list)
    incomplete_keys: list[str] = Field(default_factory=list)
    attempts: list[SourceAttemptTrace] = Field(default_factory=list)
    cross_source_issues: list[ValidationIssue] = Field(default_factory=list)
    completed_at: datetime = Field(default_factory=lambda: datetime.now(UTC))

    @property
    def is_fully_complete(self) -> bool:
        return not self.missing_keys and not self.incomplete_keys

    @property
    def coverage_ratio(self) -> float:
        if not self.target_keys:
            return 1.0 if self.records else 0.0
        captured = len(self.target_keys) - len(self.missing_keys)
        return max(0.0, min(1.0, captured / len(self.target_keys)))

    def get(self, key: str | Period) -> TRecord | None:
        label = key.label if isinstance(key, Period) else key
        for rec in self.records:
            if rec.record_key == label:
                return rec
        return None

    def to_db_records(self, *, include_provenance: bool = True) -> list[dict[str, Any]]:
        return [
            rec.to_db_dict(include_provenance=include_provenance)
            for rec in self.records
        ]

    @property
    def df(self) -> pd.DataFrame:
        rows = self.to_db_records(include_provenance=False)
        if not rows:
            return pd.DataFrame()
        return pd.DataFrame(rows)
