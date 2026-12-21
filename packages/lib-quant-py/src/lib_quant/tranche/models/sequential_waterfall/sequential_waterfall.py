from lib_quant.tranche.models.tranche.tranche import Tranche
from lib_quant.tranche.models.waterfall_payment.waterfall_payment import (
    WaterfallPayment,
)
from lib_shared.core.utils.base_model.base_model import BaseModel


class SequentialWaterfall(BaseModel):
    tranches: list[Tranche]

    def run(
        self,
        pool_interest: list[float],
        pool_principal: list[float],
        pool_loss: list[float],
    ) -> list[WaterfallPayment]:
        raise NotImplementedError("SequentialWaterfall.run is not implemented yet")
