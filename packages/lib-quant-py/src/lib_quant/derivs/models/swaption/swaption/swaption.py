from lib_quant.derivs.models.option.option import Option
from lib_quant.instrument.models.base_instrument.base_instrument import BaseInstrument


class Swaption(Option):
    underlying: BaseInstrument
