import asyncio

from lib_ai.agent.utils.ai_message.ai_message import AIMessage
from lib_ai.model.llm.llm import Llm
from lib_config.database.database import database_config
from lib_model.chat.message.constants import MessageRole
from lib_shared.core.utils.base_model.base_model import BaseModel
from lib_shared.database.utils.database.database import Database


async def run_agent() -> None:
    try:
        database = Database(config=database_config)
        await database.initialize()
        BaseModel.rebuild()

        llm = Llm()
        response = await llm.run(
            [
                AIMessage(
                    text="hello world!",
                    role=MessageRole.USER,
                )
            ]
        )
        if response is not None:
            print(response.text)

    finally:
        await database.close()


def main():
    asyncio.run(run_agent())


if __name__ == "__main__":
    main()
