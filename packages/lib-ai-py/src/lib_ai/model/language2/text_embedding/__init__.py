from lib_ai.model.language.base_language import BaseLanguage
from lib_ai.model.language.text_embedding._text_embedding import (
    _TextEmbedding,
    _TextEmbeddingModel,
)


class TextEmbeddingModel(_TextEmbeddingModel): ...


class TextEmbedding(
    _TextEmbedding,
    BaseLanguage,
    TextEmbeddingModel,
): ...
