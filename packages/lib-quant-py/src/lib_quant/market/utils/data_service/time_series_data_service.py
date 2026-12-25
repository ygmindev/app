from collections.abc import Sequence
from datetime import date

from lib_ai.data.table_data import TableData
from lib_ai.data.time_series_data import TimeSeriesData
from lib_quant.datetime.models.period.period import Period
from lib_quant.market.models.resolution.resolved_market import ResolvedMarket
from lib_quant.market.utils.data_service.base_data_service import BaseDataService


class TimeSeriesDataService(BaseDataService[TimeSeriesData]):
    """Data indexed by date: `load` returns every date, `history` a range, `at` one date."""

    async def load(
        self,
        keys: Sequence[str | Period] | None = None,
        *,
        fields: Sequence[str] | None = None,
        sources: Sequence[str] | None = None,
    ) -> TimeSeriesData:
        return await self.history(keys, fields=fields, sources=sources)

    async def history(
        self,
        keys: Sequence[str | Period] | None = None,
        *,
        fields: Sequence[str] | None = None,
        start: date | None = None,
        end: date | None = None,
        sources: Sequence[str] | None = None,
    ) -> TimeSeriesData:
        return await self.loader.history(keys, fields=fields, start=start, end=end, sources=sources)

    async def at(
        self,
        keys: Sequence[str | Period] | None = None,
        *,
        fields: Sequence[str] | None = None,
        as_of_date: date | None = None,
        sources: Sequence[str] | None = None,
    ) -> TableData:
        return await self.loader.at(keys, fields=fields, as_of_date=as_of_date, sources=sources)

    async def resolve(
        self,
        keys: Sequence[str | Period] | None = None,
        *,
        as_of_date: date | None = None,
        sources: Sequence[str] | None = None,
    ) -> ResolvedMarket:
        return await self.loader.resolve(keys, as_of_date=as_of_date, sources=sources)
