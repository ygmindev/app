import asyncio
import os
from collections.abc import Awaitable, Callable
from datetime import date
from uuid import uuid4

import pytest
from lib_ai.data.table_data import TableData
from lib_config.database.database import database_config
from lib_model.core.utils.database_entity.database_entity import DatabaseEntity
from lib_model.market.market_collection_run.market_collection_run import (
    MarketCollectionRun,
)
from lib_model.market.market_data_point.constants import MARKET_DATA_POINT_KEYS
from lib_model.market.market_data_point.market_data_point import MarketDataPoint
from lib_quant.datetime.models.period.period import Period
from lib_quant.market import (
    HeuristicExtractor,
    MarketDataLoader,
    MarketDataStore,
    SofrMarketService,
    SofrMarketSpec,
    TreasuryMarketService,
    TreasuryMarketSpec,
)
from lib_quant.market.utils.market_service import (
    OPENBB_SOFR_URL,
    OPENBB_TREASURY_URL,
)
from lib_shared.database.utils.database.database import Database
from pymongo import AsyncMongoClient
from pymongo.errors import DuplicateKeyError

from ._helpers import MockTransport, json_payload

MONGO_URL = os.environ.get("TEST_MONGO_URL", "mongodb://localhost:27017")
_NOV_18, _NOV_19 = date(2026, 11, 18), date(2026, 11, 19)


def _with_database(test: Callable[[Database], Awaitable[None]]) -> None:
    async def _run() -> None:
        client = AsyncMongoClient(MONGO_URL, serverSelectionTimeoutMS=500)
        try:
            await client.admin.command("ping")
        except Exception:
            pytest.skip(f"no MongoDB at {MONGO_URL}")
        name = f"market_test_{uuid4().hex}"
        config = database_config.clone(database=name, host=MONGO_URL, username=None, password=None)
        try:
            async with Database(config=config) as database:
                await test(database)
        finally:
            await client.drop_database(name)
            await client.close()

    asyncio.run(_run())


def _point(
    source: str,
    key: str,
    value: float | None,
    day: date,
    *,
    field: str = "yield_rate",
    text: str | None = None,
) -> MarketDataPoint:
    return MarketDataPoint(
        run_id="r",
        domain="TREASURY",
        record_key=key,
        as_of_date=day,
        field_name=field,
        value=value,
        value_text=text,
        source=source,
        source_url=f"test://{source}",
    )


def _rows(table: TableData) -> list[dict]:
    return table.to_dataframe().to_dicts()


async def _collect_and_save(
    database: Database, day: str = "2026-11-19", year_2: float = 0.0476
) -> MarketCollectionRun:
    transport = MockTransport(
        responses={
            OPENBB_TREASURY_URL: json_payload(
                OPENBB_TREASURY_URL, [{"date": day, "year_2": year_2}]
            )
        }
    )
    collection = await TreasuryMarketService(
        database=None,
        extractor=HeuristicExtractor(),
        spec=TreasuryMarketSpec(target_keys=["2Y"]),
        transport=transport,
    ).collect()
    return await MarketDataStore(database=database).save(collection)


def test_market_entities_registered() -> None:
    for entity in (MarketDataPoint, MarketCollectionRun):
        assert issubclass(entity, DatabaseEntity)
        assert entity in database_config.resources


def test_empty_sources_and_run_source_conversion() -> None:
    async def _run() -> None:
        empty = await TreasuryMarketService(extractor=HeuristicExtractor(), sources=[]).collect()
        assert empty.sources == []
        assert empty.observations == []

        transport = MockTransport(
            responses={
                OPENBB_TREASURY_URL: json_payload(
                    OPENBB_TREASURY_URL, [{"date": "2026-11-19", "year_2": 0.0476}]
                )
            }
        )
        collection = await TreasuryMarketService(
            extractor=HeuristicExtractor(),
            spec=TreasuryMarketSpec(target_keys=["2Y"]),
            transport=transport,
        ).collect()
        run_sources = [
            MarketDataStore._to_run_source(
                source, sum(1 for obs in collection.observations if obs.source == source.source)
            )
            for source in collection.sources
        ]
        assert [s.source for s in run_sources] == ["openbb", "fred", "derivative_logic"]
        assert run_sources[0].n_observations == 1
        assert len(run_sources[0].attempts) == 1
        assert run_sources[0].attempts[0].transport_status == "SUCCESS"

    asyncio.run(_run())


def test_store_upsert_history_and_unique_index() -> None:
    async def _test(database: Database) -> None:
        first = await _collect_and_save(database, "2026-11-19", 0.0476)
        second = await _collect_and_save(database, "2026-11-19", 0.0480)
        await _collect_and_save(database, "2026-11-20", 0.0482)
        assert first.id != second.id

        found = await database.find({}, MarketDataPoint, sort=[("as_of_date", 1)])
        assert [(p.as_of_date, p.value) for p in found.result] == [
            (date(2026, 11, 19), 0.0480),
            (date(2026, 11, 20), 0.0482),
        ]
        runs = (await database.find({}, MarketCollectionRun)).result
        assert len(runs) == 3

        duplicate = MarketDataPoint(**found.result[0].model_dump(exclude={"id"}))
        with pytest.raises(DuplicateKeyError):
            await database.create(duplicate)

    _with_database(_test)


def test_loader_at_history_and_source_priority() -> None:
    async def _test(database: Database) -> None:
        await database.upsert_many(
            [
                _point("openbb", "2Y", 0.0470, _NOV_18),
                _point("fred", "5Y", 0.0440, _NOV_18),
                _point("openbb", "2Y", 0.0476, _NOV_19),
                _point("fred", "2Y", 0.0480, _NOV_19),
                _point("fred", "5Y", 0.0450, _NOV_19),
                _point("openbb", "2Y", 99.5, _NOV_19, field="price"),
                _point("openbb", "2Y", None, _NOV_19, field="cusip", text="91282CKX"),
            ],
            MarketDataPoint,
            MARKET_DATA_POINT_KEYS,
        )
        loader = MarketDataLoader(spec=TreasuryMarketSpec(), database=database)

        latest = await loader.at(["2Y", Period(years=5)], fields=["yield_rate"])
        assert _rows(latest) == [
            {
                "record_key": "2Y",
                "as_of_date": _NOV_19,
                "source": "openbb",
                "yield_rate": 0.0476,
            },
            {
                "record_key": "5Y",
                "as_of_date": _NOV_19,
                "source": "fred",
                "yield_rate": 0.0450,
            },
        ]
        fred_first = await loader.at(["2Y"], fields=["yield_rate"], sources=["fred", "openbb"])
        assert _rows(fred_first)[0]["yield_rate"] == 0.0480
        assert _rows(fred_first)[0]["source"] == "fred"

        all_fields = await loader.at(["2Y"])
        assert all_fields.columns == [
            "record_key",
            "as_of_date",
            "source",
            "yield_rate",
            "price",
            "cusip",
        ]
        assert _rows(all_fields)[0]["cusip"] == "91282CKX"
        assert _rows(all_fields)[0]["source"] == "openbb"

        hist = await loader.history(["2Y", "5Y"], fields=["yield_rate"])
        assert [r["as_of_date"] for r in _rows(hist)] == [_NOV_18, _NOV_19]

        for bad in ([], ["rate"], ["as_of_date"]):
            with pytest.raises(ValueError, match="fields must be among"):
                await loader.at(["2Y"], fields=bad)

        await database.upsert_many(
            [_point("openbb", "3M", 0.0410, _NOV_18)],
            MarketDataPoint,
            MARKET_DATA_POINT_KEYS,
        )
        filled = await loader.at(["3M", "2Y"], fields=["yield_rate"])
        assert _rows(filled) == [
            {
                "record_key": "3M",
                "as_of_date": _NOV_18,
                "source": "openbb",
                "yield_rate": 0.0410,
            },
            {
                "record_key": "2Y",
                "as_of_date": _NOV_19,
                "source": "openbb",
                "yield_rate": 0.0476,
            },
        ]
        exact = await loader.at(["3M", "2Y"], fields=["yield_rate"], as_of_date=_NOV_19)
        assert _rows(exact) == [
            {
                "record_key": "3M",
                "as_of_date": None,
                "source": None,
                "yield_rate": None,
            },
            {
                "record_key": "2Y",
                "as_of_date": _NOV_19,
                "source": "openbb",
                "yield_rate": 0.0476,
            },
        ]

    _with_database(_test)


def test_loader_resolve_and_max_age() -> None:
    async def _test(database: Database) -> None:
        await database.upsert_many(
            [
                _point("openbb", "2Y", 0.0476, _NOV_19),
                _point("fred", "2Y", 0.0500, _NOV_19),
                _point("openbb", "5Y", 0.0450, date(2026, 11, 1)),
            ],
            MarketDataPoint,
            MARKET_DATA_POINT_KEYS,
        )
        recent = await MarketDataLoader(spec=TreasuryMarketSpec(), database=database).resolve(
            ["2Y", "5Y"]
        )
        assert [r.record_key for r in recent.records] == ["2Y"]
        assert recent.missing_keys == ["5Y"] and recent.has_discrepancies

        wide = await MarketDataLoader(
            spec=TreasuryMarketSpec(), database=database, max_age_days=30
        ).resolve(["2Y", "5Y"])
        assert [r.record_key for r in wide.records] == ["2Y", "5Y"]

    _with_database(_test)


def test_service_collect_then_read() -> None:
    async def _test(database: Database) -> None:
        transport = MockTransport(
            responses={
                OPENBB_TREASURY_URL: json_payload(
                    OPENBB_TREASURY_URL, [{"date": "2026-11-19", "year_2": 0.0476}]
                ),
                OPENBB_SOFR_URL: json_payload(
                    OPENBB_SOFR_URL,
                    [{"date": "2026-11-19", "rate": 0.0430, "record_key": "OVERNIGHT"}],
                ),
            }
        )
        treasury = TreasuryMarketService(
            database=database,
            extractor=HeuristicExtractor(),
            spec=TreasuryMarketSpec(target_keys=["2Y"]),
            transport=transport,
        )
        sofr = SofrMarketService(
            database=database,
            extractor=HeuristicExtractor(),
            spec=SofrMarketSpec(target_keys=["OVERNIGHT"]),
            transport=transport,
        )
        await asyncio.gather(treasury.collect(), sofr.collect())

        latest = await treasury.at(fields=["yield_rate"])
        assert _rows(latest) == [
            {
                "record_key": "2Y",
                "as_of_date": _NOV_19,
                "source": "openbb",
                "yield_rate": 0.0476,
            }
        ]
        hist = await treasury.history(fields=["yield_rate"])
        assert _rows(hist) == [{"as_of_date": _NOV_19, "yield_rate_2Y": 0.0476}]
        resolved = await treasury.resolve()
        assert [r.record_key for r in resolved.records] == ["2Y"]

        read_only = TreasuryMarketService(spec=TreasuryMarketSpec(target_keys=["2Y"]))
        assert _rows(await read_only.at(fields=["yield_rate"]))[0]["yield_rate"] == 0.0476
        assert read_only._collector is None
        assert _rows(await sofr.at(fields=["rate"]))[0]["rate"] == 0.0430

    _with_database(_test)
