from lib_shared.core.utils.base_model import BaseModel
from lib_shared.core.utils.field.field import Field
from lib_shared.core.utils.get_env import get_env


class RedisConfigModel(BaseModel):
    url: str = Field()
    max_pool: int = Field()


redis_config = RedisConfigModel(
    url=get_env("SERVER_DB_REDIS_URL") or "",
    max_pool=10,
)
