from collections import Counter

from beanie import PydanticObjectId
from lib_model.market.market_collection_run.market_collection_run import (
    MarketCollectionRun,
    MarketRunAttempt,
    MarketRunSource,
)
from lib_model.market.market_data_point.constants import MARKET_DATA_POINT_KEYS
from lib_model.market.market_data_point.market_data_point import (
    MarketDataPoint,
    MarketObservationBase,
)
from lib_quant.market.models.collection.market_collection import (
    MarketCollection,
    SourceCollection,
)
from lib_quant.market.models.observation.market_observation import MarketObservation
from lib_shared.core.utils.base_model.base_model import BaseModel
from lib_shared.core.utils.logger.logger import logger
from lib_shared.database.utils.database.database import Database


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

    async def save(self, collection: MarketCollection) -> MarketCollectionRun:
        observations = collection.observations
        points = self.to_data_points(observations)
        run = self.to_run(collection, observations=observations)

        await self.database.upsert_many(points, MarketDataPoint, MARKET_DATA_POINT_KEYS)
        await self.database.create(run)
        logger.info(
            "market_data_store.save domain=%s run_id=%s points=%d sources=%d",
            run.domain,
            run.id,
            len(points),
            len(run.sources),
        )
        return run

    @staticmethod
    def to_data_points(observations: list[MarketObservation]) -> list[MarketDataPoint]:
        shared = set(MarketObservationBase.model_fields)
        return [MarketDataPoint(**obs.model_dump(include=shared)) for obs in observations]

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
    def _to_run_source(source: SourceCollection, n_observations: int) -> MarketRunSource:
        return MarketRunSource(
            source=source.source,
            n_records=source.n_records,
            n_observations=n_observations,
            error=source.error,
            target_keys=list(source.target_keys),
            missing_keys=list(source.missing_keys),
            incomplete_keys=list(source.incomplete_keys),
            attempts=[MarketRunAttempt.model_validate(a.model_dump()) for a in source.attempts],
            completed_at=source.completed_at,
        )
