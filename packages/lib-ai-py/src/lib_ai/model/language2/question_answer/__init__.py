from lib_ai.model.language.base_language import BaseLanguage
from lib_ai.model.language.question_answer._question_answer import (
    _QuestionAnswer,
    _QuestionAnswerModel,
)


class QuestionAnswerModel(_QuestionAnswerModel): ...


class QuestionAnswer(
    _QuestionAnswer,
    BaseLanguage,
    QuestionAnswerModel,
): ...
