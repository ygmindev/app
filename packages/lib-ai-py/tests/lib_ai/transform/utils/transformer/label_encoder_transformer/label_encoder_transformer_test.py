from lib_ai.data.table_data import TableData
from lib_ai.transform.utils.transformer.label_encoder_transformer.label_encoder_transformer import (
    LabelEncoderTransformer,
)


def test_works() -> None:
    data = TableData.from_dict({"str": ["a", "b", "c"]})
    assert (
        LabelEncoderTransformer()
        .fit_transform(data=data)
        .equals(TableData.from_dict({"str": [0.0, 1.0, 2.0]}))
    )
    assert (
        LabelEncoderTransformer(labels=[["c", "b", "a"]])
        .fit_transform(data=data)
        .equals(TableData.from_dict({"str": [2.0, 1.0, 0.0]}))
    )
