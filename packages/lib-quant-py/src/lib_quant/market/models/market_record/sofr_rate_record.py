from typing import ClassVar

from lib_shared.core.utils.field.field import Field

from lib_quant.market.constants import SofrRateType
from lib_quant.market.models.market_record.base_market_record import BaseMarketRecord


class SofrRateRecord(BaseMarketRecord):
    """
    Canonical SOFR market record: Overnight SOFR, the 30/90/180-day compounded
    averages and Term SOFR tenors, as normalized decimals (e.g. 0.0391 for 3.91%).
    """

    MERGEABLE_FIELDS: ClassVar[tuple[str, ...]] = ("rate", "as_of_date")

    TIME_VARYING_FIELDS: ClassVar[tuple[str, ...]] = ("rate",)

    rate_type: SofrRateType = Field(default=SofrRateType.OVERNIGHT)
    tenor: str = Field(default="1D")
    rate: float | None = Field(default=None)
