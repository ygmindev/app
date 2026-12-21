import datetime

import numpy as np
from lib_quant.simulation.models.base_simulator.base_simulator import (
    BaseSimulator,
    TCalib,
    TSim,
)
from lib_quant.simulation.models.calibration_result.calibration_result import TParams
from lib_quant.simulation.models.simulation_result.simulation_result import (
    SimulationResult,
)


class RatesSimulator(
    BaseSimulator[
        TParams,
        TCalib,
        TSim,
        SimulationResult,
    ]
):
    def _step(
        self,
        state: np.ndarray,
        t: float,
        dt: float,
        dW: np.ndarray,  # noqa: N803
    ) -> np.ndarray:
        raise NotImplementedError("Subclasses must implement this method")

    def _draw(
        self,
        params: TSim,
        n_steps: int,
        dt: float,
    ) -> np.ndarray:
        z = self._rng.standard_normal((params.n_paths, n_steps))
        return z * np.sqrt(dt)

    def _simulate(
        self,
        params: TSim,
    ) -> SimulationResult:
        start = params.start
        step = params.step
        period = params.period
        n_paths = params.n_paths

        if isinstance(period, datetime.date):
            end = period
        else:
            end = self.calendar.advance(
                period=period,
                start=start,
            )
        dates = self.calendar.business_days(
            end=end,
            start=start,
            step=step,
        )

        T = self.calendar.year_fraction(end=end, start=start)  # noqa: N806
        n_steps = len(dates) - 1
        dt = T / n_steps

        dW = self._draw(params, n_steps, dt)  # noqa: N806
        values = np.zeros((n_paths, n_steps + 1))
        values[:, 0] = params.initial_value
        times = np.linspace(0.0, T, n_steps + 1)
        for i in range(n_steps):
            values[:, i + 1] = self._step(
                state=values[:, i],
                t=times[i],
                dt=dt,
                dW=dW[:, i],
            )
        return SimulationResult(
            values=values,
            dates=dates,
        )
