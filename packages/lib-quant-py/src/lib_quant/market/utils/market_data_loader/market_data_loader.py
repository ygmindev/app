from collections.abc import Sequence
from datetime import date, timedelta
from typing import Any

from lib_ai.data.table_data import TableData
from lib_ai.data.time_series_data import TimeSeriesData
from lib_model.market.market_data_point.market_data_point import (
    MarketDataPoint,
    MarketObservationBase,
)
from lib_quant.datetime.models.period.period import Period
from lib_quant.market.constants import MarketSourceName
from lib_quant.market.models.dataset.dataset import Dataset
from lib_quant.market.models.observation.market_observation import MarketObservation
from lib_quant.market.models.resolution.market_resolver import MarketResolver
from lib_quant.market.models.resolution.resolved_market import (
    ResolvedMarket,
    ResolvedObservation,
)
from lib_shared.core.utils.base_model.base_model import BaseModel
from lib_shared.core.utils.field.field import Field
from lib_shared.database.utils.database.database import Database


class MarketDataLoader(BaseModel):
    """
    Domain-bound reader over saved `MarketDataPoint` observations for `dataset`.

    Choosing among sources happens at read time from the order of `sources`: the
    first is preferred and later ones fill what it doesn't have. Keys are record
    keys (`"5Y"`) or `Period`s; `None` uses `dataset.target_keys`.

    - `at`: one row per key (`record_key`, `as_of_date`, `source`, `<field>`, ...);
      with `as_of_date=None`, each key uses its latest value within `dataset.max_age_days`
    - `history`: wide time series, one row per date with `<field>_<key>` columns
    - `resolve`: the full `ResolvedMarket` for one date, with records and issues
    """

    dataset: Dataset
    database: Database
    sources: list[str] = Field(
        default_factory=lambda: [source.value for source in MarketSourceName]
    )

    async def _resolve_points(
        self,
        dataset: Dataset,
        sources: list[str],
        *,
        as_of_date: date | None = None,
        fields: list[str] | None = None,
    ) -> ResolvedMarket:
        query = self._query(dataset, sources, fields)
        if as_of_date is not None:
            query["as_of_date"] = as_of_date
        else:
            newest = await self.database.find(
                query, MarketDataPoint, limit=1, sort=[("as_of_date", -1)]
            )
            if not newest.result:
                return MarketResolver(dataset=dataset).resolve([])
            oldest_kept = newest.result[0].as_of_date - timedelta(days=dataset.max_age_days)
            query["as_of_date"] = {"$gte": oldest_kept}
        points = (await self.database.find(query, MarketDataPoint)).result
        return MarketResolver(dataset=dataset).resolve(self._observations(points, sources))

    async def resolve(
        self,
        keys: Sequence[str | Period] | None = None,
        *,
        as_of_date: date | None = None,
        sources: Sequence[str] | None = None,
    ) -> ResolvedMarket:
        """Resolve one date's data (the latest by default) into records and issues."""
        return await self._resolve_points(
            self._scoped_dataset(keys),
            list(sources or self.sources),
            as_of_date=as_of_date,
        )

    async def at(
        self,
        keys: Sequence[str | Period] | None = None,
        *,
        fields: Sequence[str] | None = None,
        as_of_date: date | None = None,
        sources: Sequence[str] | None = None,
    ) -> TableData:
        """
        Long-format snapshot: one row per key
        (`record_key`, `as_of_date`, `source`, `<field>`, ...).
        """
        dataset = self._scoped_dataset(keys)
        resolved_fields = self._fields(dataset, fields)
        resolved = await self._resolve_points(
            dataset,
            list(sources or self.sources),
            as_of_date=as_of_date,
            fields=resolved_fields,
        )
        return self._snapshot(dataset, resolved_fields, resolved.rows)

    async def history(
        self,
        keys: Sequence[str | Period] | None = None,
        *,
        fields: Sequence[str] | None = None,
        start: date | None = None,
        end: date | None = None,
        sources: Sequence[str] | None = None,
    ) -> TimeSeriesData:
        """The `fields` (all by default) of each key on every date in `start`..`end`."""
        dataset = self._scoped_dataset(keys)
        resolved_fields = self._fields(dataset, fields)
        resolved_sources = list(sources or self.sources)
        query = self._query(dataset, resolved_sources, resolved_fields)
        window = {op: bound for op, bound in (("$gte", start), ("$lte", end)) if bound}
        if window:
            query["as_of_date"] = window
        points = (await self.database.find(query, MarketDataPoint)).result
        return self._time_series(dataset, resolved_fields, resolved_sources, points)

    def _scoped_dataset(self, keys: Sequence[str | Period] | None) -> Dataset:
        if keys is None:
            return self.dataset
        labels = [key.label if isinstance(key, Period) else key for key in keys]
        return self.dataset.clone(target_keys=labels)

    @staticmethod
    def _fields(dataset: Dataset, fields: Sequence[str] | None) -> list[str] | None:
        if fields is None:
            return None
        stored = list(dataset.stored_fields)
        unknown = [f for f in fields if f not in stored]
        if not fields or unknown:
            raise ValueError(
                f"fields must be among {stored} for {dataset.domain}; got {list(fields)}"
            )
        return list(fields)

    @staticmethod
    def _query(
        dataset: Dataset,
        sources: list[str],
        fields: list[str] | None = None,
    ) -> dict[str, Any]:
        query: dict[str, Any] = {
            "domain": str(dataset.domain),
            "source": {"$in": sources},
        }
        if dataset.target_keys:
            query["record_key"] = {"$in": list(dataset.target_keys)}
        if fields is not None:
            query["field_name"] = {"$in": fields}
        return query

    @staticmethod
    def _snapshot(
        dataset: Dataset,
        fields: list[str] | None,
        rows: list[ResolvedObservation],
    ) -> TableData:
        if fields is None:
            present = {row.field_name for row in rows}
            fields = [f for f in dataset.stored_fields if f in present]
        if not rows:
            return TableData.from_dict(
                {
                    "record_key": [],
                    "as_of_date": [],
                    "source": [],
                    **{f: [] for f in fields},
                }
            )

        target_keys = list(dataset.target_keys) or sorted({row.record_key for row in rows})
        chosen = {(row.record_key, row.field_name): row for row in rows}
        dates_by_key: dict[str, date] = {}
        source_by_key: dict[str, tuple[int, str]] = {}
        for row in rows:
            prev = dates_by_key.get(row.record_key)
            if prev is None or row.as_of_date > prev:
                dates_by_key[row.record_key] = row.as_of_date
            held = source_by_key.get(row.record_key)
            if held is None or row.source_rank < held[0]:
                source_by_key[row.record_key] = (row.source_rank, row.source)

        columns: dict[str, list[Any]] = {
            "record_key": target_keys,
            "as_of_date": [dates_by_key.get(key) for key in target_keys],
            "source": [
                None if (held := source_by_key.get(key)) is None else held[1] for key in target_keys
            ],
        }
        for field_name in fields:
            columns[field_name] = [
                None if (row := chosen.get((key, field_name))) is None else row.selected.typed_value
                for key in target_keys
            ]
        return TableData.from_dict(columns)

    @staticmethod
    def _time_series(
        dataset: Dataset,
        fields: list[str] | None,
        sources: list[str],
        points: list[MarketDataPoint],
    ) -> TimeSeriesData:
        if fields is None:
            present = {point.field_name for point in points}
            fields = [f for f in dataset.stored_fields if f in present]
        rank = {source: position for position, source in enumerate(sources, 1)}
        best: dict[tuple[date, str, str], MarketDataPoint] = {}
        for point in points:
            slot = (point.as_of_date, point.record_key, point.field_name)
            held = best.get(slot)
            if held is None or rank[point.source] < rank[held.source]:
                best[slot] = point

        dates = sorted({as_of for as_of, _, _ in best})
        target_keys = list(dataset.target_keys) or sorted({key for _, key, _ in best})
        columns: dict[str, list[Any]] = {"as_of_date": dates}
        for field_name in fields:
            for key in target_keys:
                column = []
                for as_of in dates:
                    point = best.get((as_of, key, field_name))
                    column.append(None if point is None else point.typed_value)
                columns[f"{field_name}_{key}"] = column
        return TimeSeriesData.from_dict(columns, time_column="as_of_date")

    @staticmethod
    def _observations(points: list[MarketDataPoint], sources: list[str]) -> list[MarketObservation]:
        rank = {source: position for position, source in enumerate(sources, 1)}
        shared = set(MarketObservationBase.model_fields)
        return [
            MarketObservation(
                **point.model_dump(include=shared),
                source_rank=rank[point.source],
            )
            for point in points
        ]
