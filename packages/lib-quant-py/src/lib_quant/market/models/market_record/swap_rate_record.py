from typing import ClassVar

from lib_shared.core.utils.field.field import Field

from lib_quant.datetime.models.period.period import Period
from lib_quant.derivs.models.swap.ois.ois import Ois
from lib_quant.market.models.market_record.base_market_record import BaseMarketRecord
from lib_quant.market.utils.financial_parser.financial_parser import FinancialParser
from lib_quant.pricing.models.quote.swap_quote.swap_quote import SwapQuote


class SwapRateRecord(BaseMarketRecord):
    MERGEABLE_FIELDS: ClassVar[tuple[str, ...]] = ("rate", "as_of_date")
    TIME_VARYING_FIELDS: ClassVar[tuple[str, ...]] = ("rate",)

    tenor: str
    rate: float | None = Field(default=None)

    @property
    def period(self) -> Period | None:
        return FinancialParser.tenor_to_period(self.tenor)

    def to_quote(self) -> SwapQuote | None:
        """Quote for `OisCurve` bootstrapping."""
        if self.rate is None or self.period is None:
            return None
        return SwapQuote(asset=Ois(tenor=self.period), value=self.rate)
