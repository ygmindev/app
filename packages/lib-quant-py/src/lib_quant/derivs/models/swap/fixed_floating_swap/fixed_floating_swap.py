from lib_quant.derivs.models.swap.fixed_leg.fixed_leg import FixedLeg
from lib_quant.derivs.models.swap.floating_leg.floating_leg import FloatingLeg
from lib_quant.derivs.models.swap.swap import Swap


class FixedFloatingSwap(Swap):
    pay_leg: FixedLeg  # ty: ignore[incompatible-mutable-override]
    receive_leg: FloatingLeg  # ty: ignore[incompatible-mutable-override]
