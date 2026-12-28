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
        points = self.to_data_points(collection.observations)
        run = self.to_run(collection)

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
    def to_run(collection: MarketCollection) -> MarketCollectionRun:
        return MarketCollectionRun(
            id=PydanticObjectId(collection.run_id),
            domain=str(collection.domain),
            sources=[MarketDataStore._to_run_source(source) for source in collection.sources],
        )

    @staticmethod
    def _to_run_source(source: SourceCollection) -> MarketRunSource:
        return MarketRunSource(
            source=source.source,
            n_records=source.n_records,
            error=source.error if source.n_records else source.failure_summary,
            attempts=[MarketRunAttempt.model_validate(a.model_dump()) for a in source.attempts],
        )
