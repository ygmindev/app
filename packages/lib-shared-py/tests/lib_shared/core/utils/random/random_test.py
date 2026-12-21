from lib_shared.core.utils.random import random


def test_works() -> None:
    min_value = 10
    max_value = 1000
    n_decimals = 2
    value = random(
        min_value=min_value,
        max_value=max_value,
        n_decimals=n_decimals,
    )
    assert min_value <= value <= max_value
    # round() drops trailing zeros (e.g. 12.50 -> 12.5), so allow up to n_decimals.
    assert len(str(value).split(".")[1]) <= n_decimals
