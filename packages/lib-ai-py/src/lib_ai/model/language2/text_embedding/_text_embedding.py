from lib_ai.data.text_data import TextData
from lib_ai.model.language.base_language import (
    BaseLanguageEvalParamsModel,
    BaseLanguageFitParamsModel,
    BaseLanguageModel,
    BaseLanguageParamsModel,
    BaseLanguagePredParamsModel,
)
from sentence_transformers import SentenceTransformer
from torch import Tensor

from lib_ai.data.matrix_data import MatrixData
from lib_ai.dataset.xy_dataset.xy_dataset import XYDataset


class _TextEmbeddingParamsModel(BaseLanguageParamsModel): ...


class _TextEmbeddingFitParamsModel(BaseLanguageFitParamsModel): ...


class _TextEmbeddingEvalParamsModel(BaseLanguageEvalParamsModel): ...


class _TextEmbeddingPredParamsModel(BaseLanguagePredParamsModel): ...


class _TextEmbeddingModel(
    BaseLanguageModel[
        _TextEmbeddingParamsModel,
        _TextEmbeddingFitParamsModel,
        _TextEmbeddingEvalParamsModel,
        _TextEmbeddingPredParamsModel,
        TextData,
        MatrixData,
    ],
): ...


class _TextEmbedding(_TextEmbeddingModel):
    def __init__(self, params: _TextEmbeddingParamsModel) -> None:
        self._model = SentenceTransformer("mixedbread-ai/mxbai-embed-large-v1")

    def predict(
        self,
        data: TextData,
        params: _TextEmbeddingPredParamsModel | None = None,
    ) -> MatrixData:
        def _predict(row: str) -> Tensor:
            return self._model.encode(row)

        return MatrixData(list(map(_predict, data.data)))

    def fit(
        self,
        dataset: XYDataset[TextData, MatrixData],
        params: _TextEmbeddingFitParamsModel | None = None,
    ) -> None: ...
