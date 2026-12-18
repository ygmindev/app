from lib_ai.data.message_data.message_data_models import MessageRole
from lib_ai.model.language.text_generation._text_generation import (
    _TextGenerationEvalParamsModel,
    _TextGenerationFitParamsModel,
    _TextGenerationParamsModel,
    _TextGenerationPredParamsModel,
)
from lib_shared.core.utils.get_item import get_item

from lib_ai.model.language.text_generation import (
    TextGeneration,
    TextGenerationModel,
)


class KnowledgeParamsModel(_TextGenerationParamsModel): ...


class KnowledgeFitParamsModel(_TextGenerationFitParamsModel): ...


class KnowledgeEvalParamsModel(_TextGenerationEvalParamsModel): ...


class KnowledgePredParamsModel(_TextGenerationPredParamsModel): ...


class KnowledgeModel(
    TextGenerationModel,
): ...


class Knowledge(
    TextGeneration,
    KnowledgeModel,
):
    def __init__(self, params: KnowledgeParamsModel) -> None:
        params["messages"] = [
            *get_item(params, "messages", []),
            {
                "content": """
                    You are a helpful assistant.
                    - Only use information available on Wikipedia
                    - You must answer the question directly, without speculation
                    - If you are not confident in your answer,
                      begin your response with "Unsure".
                """,
                "role": MessageRole.SYSTEM,
            },
        ]
        super().__init__(params)
