from typing import Sequence

import polars as pl
from lib_shared.core.utils.base_model.base_model import BaseModel
from pydantic import InstanceOf

from lib_ai.data.table_data.table_data import TableData
from lib_ai.transform.utils.transformer.transformable.transformable import Transformable

# InstanceOf keeps the transformer object itself; a parametrized annotation would make pydantic
# copy it into the base class and drop the subclass's transform().
type TableTransformer = tuple[
    Sequence[str],
    InstanceOf[Transformable],
]


class TablePipeline(BaseModel):
    """
    Applies each transformer to its own columns. Columns not claimed by any transformer
    pass through unchanged, after the transformed columns (same layout as sklearn's
    ColumnTransformer with remainder="passthrough").
    """

    transformers: list[TableTransformer]

    def fit(
        self,
        data: TableData,
        params: None = None,
    ) -> None:
        df = data.to_dataframe()
        for columns, transformer in self.transformers:
            transformer.fit(TableData(data=df.select(list(columns))))

    def transform(
        self,
        data: TableData,
        params: None = None,
    ) -> TableData:
        df = data.to_dataframe()
        parts = [
            transformer.transform(TableData(data=df.select(list(columns)))).to_dataframe()
            for columns, transformer in self.transformers
        ]
        covered = {column for columns, _ in self.transformers for column in columns}
        remainder = df.select([column for column in df.columns if column not in covered])
        return TableData(data=pl.concat([*parts, remainder], how="horizontal"))
