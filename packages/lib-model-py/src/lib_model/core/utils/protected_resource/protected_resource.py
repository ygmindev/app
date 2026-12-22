from lib_model.core.utils.database_entity.database_entity import DatabaseEntity
from lib_model.user.user.user import User
from lib_shared.core.utils.field.constants import FieldRelation
from lib_shared.core.utils.field.field import Field


class ProtectedResource(
    DatabaseEntity,
):
    createdBy: User | None = Field(  # noqa: N815
        relation=FieldRelation.MANY_TO_ONE,
        default=None,
    )
