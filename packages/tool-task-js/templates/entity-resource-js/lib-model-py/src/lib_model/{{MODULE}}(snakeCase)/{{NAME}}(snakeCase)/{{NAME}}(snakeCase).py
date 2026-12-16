# template version: 1.0.0

from lib_shared.core.utils.field.field import Field

from lib_model.core.utils.database_entity.database_entity import DatabaseEntity

from .constants import {{NAME}}(constantCase)_RESOURCE_NAME


class {{NAME}}(pascalCase)(
    DatabaseEntity,
    name={{NAME}}(constantCase)_RESOURCE_NAME,
):
    name: str = Field()
