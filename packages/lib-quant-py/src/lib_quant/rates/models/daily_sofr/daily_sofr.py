from typing import Any

import QuantLib
import QuantLib as ql  # noqa: N813
from lib_quant.curve.models.bootstrappable_curve.bootstrappable_curve import (
    BootstrappableCurve,
)
from lib_quant.datetime.models.period.period import Period
from lib_quant.rates.models.benchmark.benchmark import Benchmark
from lib_shared.core.utils.private_field.private_field import PrivateField


class DailySofr(Benchmark):
    tenor: Period = Period(days=1)  # ty: ignore[incompatible-mutable-override]
    currency: str = "USD"  # ty: ignore[incompatible-mutable-override]
    curve: BootstrappableCurve | None = None

    _index: "QuantLib.Sofr" = PrivateField()

    def model_post_init(self, __context: Any) -> None:
        super().model_post_init(__context)
        if self.curve:
            self._index = ql.Sofr(self.curve.handle)
        else:
            self._index = ql.Sofr()

    @property
    def description(self) -> str:
        return "SOFR 1D"

    @property
    def ql(self) -> ql.Sofr:
        return self._index
