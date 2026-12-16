from collections import Counter

from beanie import PydanticObjectId
from lib_model.market.market_collection_run.market_collection_run import (
    MarketCollectionRun,
    MarketRunAttempt,
    MarketRunIssue,
    MarketRunSource,
)
from lib_model.market.market_data_point.constants import MARKET_DATA_POINT_KEYS
from lib_model.market.market_data_point.market_data_point import MarketDataPoint
from lib_shared.core.utils.base_model.base_model import BaseModel
from lib_shared.database.utils.database.database import Database

from lib_quant.market.models.collection.market_collection import (
    MarketCollection,
    SourceCollection,
)
from lib_quant.market.models.collector.base_market_collector import BaseMarketCollector
from lib_quant.market.models.observation.market_observation import MarketObservation
from lib_quant.market.models.provenance.provenance import (
    SourceAttemptTrace,
    ValidationIssue,
)


class MarketDataStore(BaseModel):
    """
    Saves a collection run to the database through the shared `Database` service:

    - `MarketDataPoint`: every value every source collected (the observation table)
    - `MarketCollectionRun`: per-source results for that job

    The run's `_id` is the `run_id` of its points. Those are kept one per
    `as_of_date`: collecting again for a date replaces what an earlier run saved for
    the same source, key and field, and a new date adds a new row. Every run is kept
    as a log of what each job did. Choosing among sources happens later: see
    `MarketDataLoader`.
    """

    database: Database

    async def collect_and_save(
        self,
        collector: BaseMarketCollector,
    ) -> MarketCollectionRun:
        """Collect from every source and save the points and the run log."""
        return await self.save(await collector.collect())

    async def save(self, collection: MarketCollection) -> MarketCollectionRun:
        observations = collection.observations
        points = self.to_data_points(observations)
        run = self.to_run(collection, observations=observations)

        await self.database.upsert_many(points, MarketDataPoint, MARKET_DATA_POINT_KEYS)
        await self.database.create(run)
        return run

    @staticmethod
    def to_data_points(observations: list[MarketObservation]) -> list[MarketDataPoint]:
        return [
            MarketDataPoint(**obs.model_dump(mode="json", exclude={"source_rank"}))
            for obs in observations
        ]

    @staticmethod
    def to_run(
        collection: MarketCollection,
        observations: list[MarketObservation] | None = None,
    ) -> MarketCollectionRun:
        obs_list = collection.observations if observations is None else observations
        per_source = Counter(obs.source for obs in obs_list)
        return MarketCollectionRun(
            id=PydanticObjectId(collection.run_id),
            domain=str(collection.domain),
            sources=[
                MarketDataStore._to_run_source(source, per_source[source.source])
                for source in collection.sources
            ],
        )

    @staticmethod
    def _to_run_source(
        source: SourceCollection, n_observations: int
    ) -> MarketRunSource:
        result = source.result
        return MarketRunSource(
            source=source.source,
            n_records=source.n_records,
            n_observations=n_observations,
            error=source.error,
            target_keys=list(result.target_keys),
            missing_keys=list(result.missing_keys),
            incomplete_keys=list(result.incomplete_keys),
            attempts=[MarketDataStore._to_attempt(a) for a in result.attempts],
            completed_at=result.completed_at,
        )

    @staticmethod
    def _to_attempt(attempt: SourceAttemptTrace) -> MarketRunAttempt:
        return MarketRunAttempt(
            source_name=attempt.source_name,
            source_url=attempt.source_url,
            transport_name=attempt.transport_name,
            transport_status=str(attempt.transport_status),
            http_status=attempt.http_status,
            latency_ms=attempt.latency_ms,
            extraction_tier=(
                str(attempt.extraction_tier) if attempt.extraction_tier else None
            ),
            records_extracted=attempt.records_extracted,
            records_accepted=attempt.records_accepted,
            fields_contributed=attempt.fields_contributed,
            error_message=attempt.error_message,
            issues=[MarketDataStore._to_issue(i) for i in attempt.issues],
            started_at=attempt.started_at,
        )

    @staticmethod
    def _to_issue(issue: ValidationIssue) -> MarketRunIssue:
        return MarketRunIssue(
            field_name=issue.field_name,
            severity=str(issue.severity),
            code=issue.code,
            message=issue.message,
        )
