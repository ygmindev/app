from __future__ import annotations

from lib_model.chat.chat.chat import Chat
from lib_model.chat.content.content import Content
from lib_model.chat.message.constants import MESSAGE_RESOURCE_NAME, MessageRole
from lib_model.core.utils.protected_resource.protected_resource import ProtectedResource
from lib_shared.core.utils.field.constants import FieldRelation
from lib_shared.core.utils.field.field import Field


class Message(
    ProtectedResource,
    name=MESSAGE_RESOURCE_NAME,
):
    content: list[Content] | None = Field(default=None)

    chat: Chat | None = Field(
        relation=FieldRelation.MANY_TO_ONE,
        default=None,
    )

    role: MessageRole | None = Field(default=None)

    text: str | None = Field(default=None)
