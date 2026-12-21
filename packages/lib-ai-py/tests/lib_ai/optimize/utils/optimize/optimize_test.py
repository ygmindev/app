from typing import Any

from lib_ai.optimize.utils.optimize import optimize
from lib_ai.optimize.utils.optimize.constants import OptimizeSpaceDistribution
from lib_ai.optimize.utils.optimize.optimize import OptimizeParams


def a(xx: Any):
    print(xx)
    return 1


def test_works() -> None:
    optimize(
        OptimizeParams(
            n_trials=10,
            objective=a,
            spaces=(
                {
                    "a": (
                        OptimizeSpaceDistribution.Q_UNIFORM,
                        {"lower": 0, "upper": 5, "q": 1},
                    )
                },
            ),
        ),
    )
