from lib_quant.datetime.models.period.period import Period
from lib_quant.rates.models.benchmark.benchmark import Benchmark


class Deposit(Benchmark):
    tenor: Period = Period(days=1)

    @property
    def description(self) -> str:
        return "Deposit"
