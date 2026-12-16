from lib_ai.data.table_data import TableData
from lib_ai.transform.utils.transformer.one_hot_transformer.one_hot_transformer import (
    OneHotTransformer,
)


def test_works() -> None:
    data = TableData.from_dict({"int": [1, 2, 3], "str": ["a", "b", "c"]})
    full = OneHotTransformer().fit_transform(data=data.clone(data=data.data.clone()))
    assert set(full.columns) == {"int_1", "int_2", "int_3", "str_a", "str_b", "str_c"}
    dropped = OneHotTransformer(is_drop_first=True).fit_transform(data=data)
    assert len(dropped.columns) == 4
