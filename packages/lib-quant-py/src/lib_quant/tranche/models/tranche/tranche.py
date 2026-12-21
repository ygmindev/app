import datetime
from typing import Any

from lib_quant.fixed_income.models.credit.credit.credit import Credit


class Tranche(Credit):
    balance: float
    interest_shortfall: float = 0.0
    realized_loss: float = 0.0

    def model_post_init(self, __context: Any) -> None:
        if self.balance == 0.0:
            self.balance = self.size

    def accrued_interest(
        self,
        settlement_date: datetime.date | None = None,
    ) -> float:
        raise NotImplementedError
