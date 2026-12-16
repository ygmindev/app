from lib_ai.model.language.base_language import BaseLanguage
from lib_ai.model.language.text_generation._text_generation import (
    _TextGeneration,
    _TextGenerationModel,
)


class TextGenerationModel(_TextGenerationModel): ...


class TextGeneration(
    _TextGeneration,
    BaseLanguage,
    TextGenerationModel,
): ...
