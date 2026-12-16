from typing import Any

from lib_model.chat.chat.chat import Chat
from lib_model.chat.message.message import Message
from lib_model.market.market_collection_run.market_collection_run import (
    MarketCollectionRun,
)
from lib_model.market.market_data_point.market_data_point import MarketDataPoint
from lib_model.user.user.user import User
from lib_shared.core.utils.base_model import BaseModel
from lib_shared.core.utils.field.field import Field
from lib_shared.core.utils.get_env import get_env


class DatabaseConfigModel(BaseModel):
    database: str = Field()
    resources: list[Any] = []
    host: str = Field()
    password: str = Field()
    username: str = Field()
    max_pool: int = Field()
    min_pool: int = Field()
    timeout: int = Field()


database_config = DatabaseConfigModel(
    database=get_env("SERVER_DB_MONGO_NAME") or "",
    resources=[
        Chat,
        MarketCollectionRun,
        MarketDataPoint,
        Message,
        User,
    ],
    host=get_env("SERVER_DB_MONGO_URL") or "",
    password=get_env("SERVER_DB_MONGO_PASSWORD") or "",
    username=get_env("SERVER_DB_MONGO_USERNAME") or "",
    max_pool=10,
    min_pool=5,
    timeout=30_000,
)
