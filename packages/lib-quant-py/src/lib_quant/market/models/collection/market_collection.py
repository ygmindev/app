from datetime import UTC, datetime

from beanie import PydanticObjectId
from lib_quant.datetime.models.period.period import Period
from lib_quant.market.constants import (
    TransportStatus,
    ValidationSeverity,
)
from lib_quant.market.models.dataset.dataset import Dataset
from lib_quant.market.models.market_record.market_record import MarketRecord
from lib_quant.market.models.observation.market_observation import MarketObservation
from lib_quant.market.models.provenance.provenance import (
    SourceAttemptTrace,
    ValidationIssue,
)
from lib_quant.market.models.resolution.market_resolver import MarketResolver
from lib_quant.market.models.resolution.resolved_market import ResolvedMarket
from lib_shared.core.utils.base_model.base_model import BaseModel
from lib_shared.core.utils.field.field import Field


class SourceCollection(BaseModel):
    """
    Output of one `ExtractSourceNode` run over a group of `MarketSource`s,
    carrying canonical records, completeness diagnostics, and audit traces.
    """

    domain: str
    source: str = Field(default="")
    rank: int = Field(default=1)
    records: list[MarketRecord] = Field(default_factory=list)
    target_keys: list[str] = Field(default_factory=list)
    missing_keys: list[str] = Field(default_factory=list)
    incomplete_keys: list[str] = Field(default_factory=list)
    attempts: list[SourceAttemptTrace] = Field(default_factory=list)
    cross_source_issues: list[ValidationIssue] = Field(default_factory=list)
    error: str | None = Field(default=None)
    completed_at: datetime = Field(default_factory=lambda: datetime.now(UTC))

    @property
    def n_records(self) -> int:
        return len(self.records)

    def get(self, key: str | Period) -> MarketRecord | None:
        label = key.label if isinstance(key, Period) else key
        return next((rec for rec in self.records if rec.record_key == label), None)

    @property
    def failure_summary(self) -> str:
        if self.error:
            return self.error
        reasons = [
            f"{a.transport_status}" + (f" ({a.error_message})" if a.error_message else "")
            for a in self.attempts
            if a.transport_status != TransportStatus.SUCCESS
        ]
        reasons += [i.message for a in self.attempts for i in a.issues if i.code.startswith("LLM_")]
        return "; ".join(dict.fromkeys(reasons)) or "no usable records"


class MarketCollection(BaseModel):
    run_id: str = Field(default_factory=lambda: str(PydanticObjectId()))
    dataset: Dataset
    sources: list[SourceCollection] = Field(default_factory=list)

    @property
    def domain(self) -> str:
        return self.dataset.domain

    @property
    def observations(self) -> list[MarketObservation]:
        rows: list[MarketObservation] = []
        for collected in self.sources:
            for record in collected.records:
                if record.as_of_date is None:
                    continue
                for field_name, prov in record.field_provenance.items():
                    if field_name == "as_of_date":
                        continue
                    raw = record.get(field_name)
                    if raw is None:
                        continue
                    numeric = isinstance(raw, int | float) and not isinstance(raw, bool)
                    rows.append(
                        MarketObservation(
                            run_id=self.run_id,
                            domain=self.domain,
                            record_key=record.record_key,
                            as_of_date=record.as_of_date,
                            field_name=field_name,
                            value=float(raw) if numeric else None,
                            value_text=None if numeric else str(raw),
                            source=collected.source,
                            source_rank=collected.rank,
                            source_url=prov.source_url,
                            raw_value=prov.raw_value,
                        )
                    )
        return rows

    def resolve(self, *, prefer_latest_as_of: bool = True) -> ResolvedMarket:
        resolved = MarketResolver(
            dataset=self.dataset,
            prefer_latest_as_of=prefer_latest_as_of,
        ).resolve(self.observations)
        unavailable = [
            ValidationIssue(
                field_name=collected.source,
                severity=ValidationSeverity.WARNING,
                code="SOURCE_UNAVAILABLE",
                message=f"{collected.source}: {collected.failure_summary}",
            )
            for collected in self.sources
            if not collected.n_records
        ]
        return resolved.clone(issues=[*unavailable, *resolved.issues])
