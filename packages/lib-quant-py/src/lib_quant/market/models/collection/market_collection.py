import pandas as pd
from beanie import PydanticObjectId
from lib_shared.core.utils.base_model.base_model import BaseModel
from lib_shared.core.utils.field.field import Field
from pydantic import SerializeAsAny

from lib_quant.market.constants import (
    MarketDomain,
    TransportStatus,
    ValidationSeverity,
)
from lib_quant.market.models.collection_result.market_data_collection_result import (
    MarketDataCollectionResult,
)
from lib_quant.market.models.market_spec.base_market_spec import BaseMarketSpec
from lib_quant.market.models.observation.market_observation import MarketObservation
from lib_quant.market.models.provenance.provenance import ValidationIssue
from lib_quant.market.models.resolution.market_resolver import (
    MarketResolver,
    ResolutionPolicy,
)
from lib_quant.market.models.resolution.resolved_market import ResolvedMarket


class SourceCollection(BaseModel):
    source: str
    rank: int
    result: MarketDataCollectionResult
    error: str | None = Field(default=None)

    @property
    def n_records(self) -> int:
        return len(self.result.records)

    @property
    def failure_summary(self) -> str:
        if self.error:
            return self.error
        reasons = [
            f"{a.source_name}: {a.transport_status}"
            + (f" ({a.error_message})" if a.error_message else "")
            for a in self.result.attempts
            if a.transport_status != TransportStatus.SUCCESS or not a.records_accepted
        ]
        return "; ".join(reasons) or "no usable records"


class MarketCollection(BaseModel):
    run_id: str = Field(default_factory=lambda: str(PydanticObjectId()))
    domain: MarketDomain
    spec: SerializeAsAny[BaseMarketSpec]
    sources: list[SourceCollection] = Field(default_factory=list)

    @property
    def observations(self) -> list[MarketObservation]:
        rows: list[MarketObservation] = []
        for collected in self.sources:
            for record in collected.result.records:
                for field_name, prov in record.field_provenance.items():
                    if field_name == "as_of_date":
                        continue
                    raw = getattr(record, field_name, None)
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

    @property
    def observations_df(self) -> pd.DataFrame:
        return pd.DataFrame([obs.model_dump(mode="json") for obs in self.observations])

    def resolve(self, policy: ResolutionPolicy | None = None) -> ResolvedMarket:
        resolved = MarketResolver(
            spec=self.spec, policy=policy or ResolutionPolicy()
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
