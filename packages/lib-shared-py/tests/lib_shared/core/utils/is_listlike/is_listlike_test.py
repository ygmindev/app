import numpy as np
from lib_shared.core.utils.is_listlike import is_listlike


def test_positive() -> None:
    assert is_listlike((1, 2))
    assert is_listlike([1, 2])
    assert is_listlike(np.array([1, 2]))


def test_negative() -> None:
    assert not is_listlike(1)
    assert not is_listlike("1")
    assert not is_listlike(True)
    assert not is_listlike({})
