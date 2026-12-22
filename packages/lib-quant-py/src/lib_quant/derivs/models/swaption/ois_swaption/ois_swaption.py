from lib_quant.derivs.models.swap.ois.ois import Ois
from lib_quant.derivs.models.swaption.swaption.swaption import Swaption
from lib_quant.instrument.models.base_instrument.base_instrument import BaseInstrument
from lib_shared.core.utils.field.field import Field


class OisSwaption(Swaption):
    underlying: BaseInstrument = Field(default_factory=lambda: Ois())
