import numpy as np

from lib_ai.core.utils.split_indices import split_indices


def test_works() -> None:
    rows = 10

    train, test = split_indices(n_rows=rows)
    assert (train == [0, 1, 2, 3, 4, 5, 6, 7]).all()
    assert (test == [8, 9]).all()

    train, test = split_indices(
        n_rows=rows,
        size=0.7,
    )
    assert (train == [0, 1, 2, 3, 4, 5, 6]).all()
    assert (test == [7, 8, 9]).all()

    train, test = split_indices(
        n_rows=rows,
        stratify=[1, 1, 1, 1, 1, 2, 2, 2, 2, 2],
        is_shuffle=True,
        random_seed=42,
    )
    assert len(test) == 2
    assert test[0] in np.arange(5)
    assert test[1] in np.arange(6, 10)
