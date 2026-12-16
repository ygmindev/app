from collections.abc import Sequence
from datetime import date, timedelta
from typing import Any

from lib_ai.data.table_data import TableData
from lib_model.market.market_data_point.market_data_point import MarketDataPoint
from lib_shared.core.utils.base_model.base_model import BaseModel
from lib_shared.core.utils.field.field import Field
from lib_shared.database.utils.database.database import Database

from lib_quant.datetime.models.period.period import Period
from lib_quant.market.constants import MarketDomain, MarketSourceName
from lib_quant.market.models.market_spec.base_market_spec import BaseMarketSpec
from lib_quant.market.models.market_spec.sofr_market_spec import SofrMarketSpec
from lib_quant.market.models.market_spec.swap_market_spec import SwapMarketSpec
from lib_quant.market.models.market_spec.treasury_market_spec import (
    TreasuryMarketSpec,
)
from lib_quant.market.models.observation.market_observation import MarketObservation
from lib_quant.market.models.resolution.market_resolver import (
    MarketResolver,
    ResolutionPolicy,
)
from lib_quant.market.models.resolution.resolved_market import ResolvedMarket

SPEC_BY_DOMAIN: dict[MarketDomain, type[BaseMarketSpec]] = {
    MarketDomain.TREASURY: TreasuryMarketSpec,
    MarketDomain.SOFR: SofrMarketSpec,
    MarketDomain.SWAP: SwapMarketSpec,
}


class MarketDataLoader(BaseModel):
    """
    Reads market data back from the saved `MarketDataPoint` table.

    Choosing among sources happens here, at read time, from the order of `sources`:
    the first is preferred and later ones fill what it doesn't have. Nothing about
    that choice is saved, so changing `sources` or `policy` re-resolves the same
    history. Keys are record keys (`"5Y"`) or `Period`s; `None` takes the domain's
    default keys.

    - `at`: one date's row of values (the latest by default)
    - `history`: one row of values per date
    - `resolve`: the full `ResolvedMarket` for one date, with records and issues

    `at` and `history` return a `TableData` with an `as_of_date` column and one
    `<field>_<key>` column per requested field and key (e.g. `yield_rate_5Y`).
    With `fields` omitted every field that has data is a column; name some, e.g.
    `["price", "coupon"]`, to get only those.
    """

    database: Database
    sources: list[str] = Field(
        default_factory=lambda: [source.value for source in MarketSourceName]
    )
    policy: ResolutionPolicy = Field(default_factory=ResolutionPolicy)
    max_age_days: int = Field(default=7)

    async def resolve(
        self,
        domain: MarketDomain,
        keys: Sequence[str | Period] | None = None,
        *,
        as_of_date: date | None = None,
        sources: Sequence[str] | None = None,
    ) -> ResolvedMarket:
        """Resolve one date's data (the latest by default) into records and issues."""
        spec = self._spec(domain, keys)
        sources = list(sources or self.sources)
        query = self._query(spec, sources)
        if as_of_date is not None:
            query["as_of_date"] = as_of_date
        else:
            newest = await self.database.find(
                query, MarketDataPoint, limit=1, sort=[("as_of_date", -1)]
            )
            if newest.result:
                oldest_kept = newest.result[0].as_of_date - timedelta(
                    days=self.max_age_days
                )
                query["as_of_date"] = {"$gte": oldest_kept}
        points = (await self.database.find(query, MarketDataPoint)).result
        return self._resolver(spec).resolve(self._observations(points, sources))

    async def at(
        self,
        domain: MarketDomain,
        keys: Sequence[str | Period] | None = None,
        *,
        fields: Sequence[str] | None = None,
        as_of_date: date | None = None,
        sources: Sequence[str] | None = None,
    ) -> TableData:
        """
        The `fields` (all by default) of each key on one date: the latest date with
        any of them unless `as_of_date` is given. A missing value is left null.
        """
        spec = self._spec(domain, keys)
        fields = self._fields(spec, fields)
        sources = list(sources or self.sources)
        query = self._query(spec, sources, fields)
        if as_of_date is None:
            newest = await self.database.find(
                query, MarketDataPoint, limit=1, sort=[("as_of_date", -1)]
            )
            if not newest.result:
                return self._table(spec, fields, sources, [])
            as_of_date = newest.result[0].as_of_date
        query["as_of_date"] = as_of_date
        points = (await self.database.find(query, MarketDataPoint)).result
        return self._table(spec, fields, sources, points)

    async def history(
        self,
        domain: MarketDomain,
        keys: Sequence[str | Period] | None = None,
        *,
        fields: Sequence[str] | None = None,
        start: date | None = None,
        end: date | None = None,
        sources: Sequence[str] | None = None,
    ) -> TableData:
        """The `fields` (all by default) of each key on every date in `start`..`end`."""
        spec = self._spec(domain, keys)
        fields = self._fields(spec, fields)
        sources = list(sources or self.sources)
        query = self._query(spec, sources, fields)
        window = {op: bound for op, bound in (("$gte", start), ("$lte", end)) if bound}
        if window:
            query["as_of_date"] = window
        points = (await self.database.find(query, MarketDataPoint)).result
        return self._table(spec, fields, sources, points)

    def _spec(
        self, domain: MarketDomain, keys: Sequence[str | Period] | None
    ) -> BaseMarketSpec:
        spec_cls = SPEC_BY_DOMAIN[MarketDomain(domain)]
        if keys is None:
            return spec_cls()
        labels = [key.label if isinstance(key, Period) else key for key in keys]
        return spec_cls(target_keys=labels)

    def _resolver(self, spec: BaseMarketSpec) -> MarketResolver:
        return MarketResolver(spec=spec, policy=self.policy)

    @staticmethod
    def _stored_fields(spec: BaseMarketSpec) -> list[str]:
        return [f for f in spec.record_cls.MERGEABLE_FIELDS if f != "as_of_date"]

    @staticmethod
    def _fields(spec: BaseMarketSpec, fields: Sequence[str] | None) -> list[str] | None:
        """The requested fields, checked; None when every field is wanted."""
        if fields is None:
            return None
        stored = MarketDataLoader._stored_fields(spec)
        unknown = [f for f in fields if f not in stored]
        if not fields or unknown:
            raise ValueError(
                f"fields must be among {stored} for {spec.domain}; got {list(fields)}"
            )
        return list(fields)

    @staticmethod
    def _query(
        spec: BaseMarketSpec,
        sources: list[str],
        fields: list[str] | None = None,
    ) -> dict[str, Any]:
        query: dict[str, Any] = {
            "domain": str(spec.domain),
            "record_key": {"$in": list(spec.target_keys)},
            "source": {"$in": sources},
        }
        if fields is not None:
            query["field_name"] = {"$in": fields}
        return query

    @staticmethod
    def _table(
        spec: BaseMarketSpec,
        fields: list[str] | None,
        sources: list[str],
        points: list[MarketDataPoint],
    ) -> TableData:
        """
        One row per date, one `<field>_<key>` column per requested field and key. On
        a date the best-ranked source that has a value for a key and field supplies
        it, which is what the resolver picks when dates agree.
        """
        if fields is None:
            present = {point.field_name for point in points}
            fields = [f for f in MarketDataLoader._stored_fields(spec) if f in present]
        rank = {source: position for position, source in enumerate(sources, 1)}
        best: dict[tuple[date, str, str], MarketDataPoint] = {}
        for point in points:
            slot = (point.as_of_date, point.record_key, point.field_name)
            held = best.get(slot)
            if held is None or rank[point.source] < rank[held.source]:
                best[slot] = point

        dates = sorted({as_of for as_of, _, _ in best})
        columns: dict[str, list[Any]] = {"as_of_date": dates}
        for field_name in fields:
            for key in spec.target_keys:
                column = []
                for as_of in dates:
                    point = best.get((as_of, key, field_name))
                    column.append(
                        None
                        if point is None
                        else point.value
                        if point.value is not None
                        else point.value_text
                    )
                columns[f"{field_name}_{key}"] = column
        return TableData.from_dict(columns)

    @staticmethod
    def _observations(
        points: list[MarketDataPoint], sources: list[str]
    ) -> list[MarketObservation]:
        rank = {source: position for position, source in enumerate(sources, 1)}
        return [
            MarketObservation(
                **point.model_dump(exclude={"id", "created"}),
                source_rank=rank[point.source],
            )
            for point in points
        ]
