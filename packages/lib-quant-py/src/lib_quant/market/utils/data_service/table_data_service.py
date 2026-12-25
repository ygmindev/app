from collections.abc import Sequence

from lib_ai.data.table_data import TableData
from lib_quant.datetime.models.period.period import Period
from lib_quant.market.utils.data_service.base_data_service import BaseDataService


class TableDataService(BaseDataService[TableData]):
    """Data without a history to read: `load` returns the latest row of each key."""

    async def load(
        self,
        keys: Sequence[str | Period] | None = None,
        *,
        fields: Sequence[str] | None = None,
        sources: Sequence[str] | None = None,
    ) -> TableData:
        return await self.loader.at(keys, fields=fields, sources=sources)
