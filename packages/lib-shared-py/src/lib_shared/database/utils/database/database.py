from contextvars import ContextVar, Token
from types import TracebackType
from typing import Any, Literal, Self, Sequence, cast

from beanie import BulkWriter, SortDirection, init_beanie
from lib_config.database.database import DatabaseConfigModel
from lib_model.core.utils.database_entity.database_entity import DatabaseEntity
from lib_shared.core.utils.base_model.base_model import BaseModel
from lib_shared.core.utils.private_field.private_field import PrivateField
from lib_shared.database.utils.database.constants import UpsertStrategy
from pymongo import AsyncMongoClient


class CreateResultModel[TType: DatabaseEntity](BaseModel):
    result: TType
    success: bool


class CreateManyResultModel[TType: DatabaseEntity](BaseModel):
    result: list[TType]
    count: int
    success: bool


class FindResultModel[TType: DatabaseEntity](BaseModel):
    result: list[TType]


class UpdateResultModel[TType: DatabaseEntity](BaseModel):
    result: TType
    success: bool


class DeleteResultModel(BaseModel):
    result: str
    success: bool


class UpsertResultModel[TType: DatabaseEntity](BaseModel):
    result: TType
    success: bool


class UpsertManyResultModel[TType: DatabaseEntity](BaseModel):
    result: list[TType]
    inserted: int
    replaced: int
    success: bool


_CURRENT_DATABASE: ContextVar["Database | None"] = ContextVar(
    "current_database",
    default=None,
)


class _Database(BaseModel):
    config: DatabaseConfigModel

    _client: AsyncMongoClient = PrivateField()
    _context_token: Token["Database | None"] | None = PrivateField(default=None)

    @classmethod
    def current(cls) -> Self | None:
        return cast(Self | None, _CURRENT_DATABASE.get())

    def model_post_init(self, __context: Any) -> None:
        self._client = AsyncMongoClient(
            host=self.config.host,
            username=self.config.username,
            password=self.config.password,
            minPoolSize=self.config.min_pool,
            maxPoolSize=self.config.max_pool,
            connectTimeoutMS=self.config.timeout,
        )

    async def initialize(self) -> None:
        DatabaseEntity.initialize()
        await init_beanie(
            database=self._client[self.config.database],
            document_models=self.config.resources,
        )

    async def close(self) -> None:
        await self._client.close()

    async def __aenter__(self) -> Self:
        try:
            await self.initialize()
        except BaseException:
            await self.close()
            raise
        self._context_token = _CURRENT_DATABASE.set(cast("Database", self))
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        try:
            await self.close()
        finally:
            if self._context_token is not None:
                _CURRENT_DATABASE.reset(self._context_token)
                self._context_token = None

    async def create[TType: DatabaseEntity](
        self,
        data: TType,
    ) -> CreateResultModel[TType]:
        await data.insert()
        return CreateResultModel(
            result=data,
            success=True,
        )

    async def create_many[TType: DatabaseEntity](
        self,
        data: list[TType],
        resource: type[TType],
    ) -> CreateManyResultModel[TType]:
        count = 0
        success = True
        try:
            await resource.insert_many(data)
            count = len(data)
        except Exception:
            success = False
            result = []
            for doc in data:
                await doc.insert()
                result.append(doc)
                count += 1
            data = result

        return CreateManyResultModel(
            result=data,
            count=count,
            success=success,
        )

    async def find[TType: DatabaseEntity](
        self,
        query: dict,
        resource: type[TType],
        limit: int | None = None,
        skip: int | None = None,
        sort: Sequence[tuple[str, Literal[-1, 1]]] | None = None,
    ) -> FindResultModel[TType]:
        result = resource.find(query, fetch_links=True)
        if skip:
            result = result.skip(skip)
        if limit:
            result = result.limit(limit)
        if sort:
            result = result.sort(
                *(
                    (
                        s[0],
                        SortDirection.ASCENDING if s[1] == 1 else SortDirection.DESCENDING,
                    )
                    for s in sort
                )
            )
        result = await result.to_list()
        return FindResultModel(result=result)

    async def update_entity[TType: DatabaseEntity](
        self,
        data: TType,
        update: dict,
    ) -> UpdateResultModel[TType]:
        for key, value in update.items():
            setattr(data, key, value)
        # not `save()`: it calls beanie's `update()`, which our `BaseModel.update` overrides
        await data.replace()
        return UpdateResultModel(
            result=data,
            success=True,
        )

    async def delete[TType: DatabaseEntity](
        self,
        data: TType,
    ) -> DeleteResultModel:
        await data.delete()
        return DeleteResultModel(
            result=data._id,
            success=True,
        )

    async def upsert[TType: DatabaseEntity](
        self,
        data: TType,
        update: dict,
        resource: type[TType],
        index_field: str = "_id",
        strategy: UpsertStrategy = UpsertStrategy.REPLACE,
    ) -> UpsertResultModel[TType]:
        index_value = getattr(data, index_field, None)
        if index_value is None:
            result = await self.create(data)
            return UpsertResultModel(
                result=result.result,
                success=result.success,
            )
        query = {index_field: index_value}
        existing = await resource.find_one(query)
        if existing is None:
            result = await self.create(data)
            return UpsertResultModel(
                result=result.result,
                success=result.success,
            )
        if strategy == UpsertStrategy.IGNORE:
            return UpsertResultModel(
                result=existing,
                success=True,
            )
        if strategy == UpsertStrategy.REPLACE:
            data.id = existing.id
            await data.replace()
            return UpsertResultModel(
                result=data,
                success=True,
            )
        if strategy == UpsertStrategy.UPDATE:
            result = await self.update_entity(
                data=data,
                update=update,
            )
            return UpsertResultModel(
                result=result.result,
                success=result.success,
            )
        raise ValueError(f"Unknown upsert strategy: {strategy}")

    async def upsert_many[TType: DatabaseEntity](
        self,
        data: list[TType],
        resource: type[TType],
        index_fields: Sequence[str],
        batch_size: int = 500,
    ) -> UpsertManyResultModel[TType]:
        """
        Save `data`, replacing the stored document that has the same values for
        `index_fields` and inserting the rest, in a single bulk write. If several of
        `data` share a key, the last one wins.
        """
        by_key = {tuple(getattr(d, f) for f in index_fields): d for d in data}
        keys = list(by_key)

        stored: dict[tuple, TType] = {}
        for start in range(0, len(keys), batch_size):
            query = {
                "$or": [
                    dict(zip(index_fields, key, strict=True))
                    for key in keys[start : start + batch_size]
                ]
            }
            for doc in await resource.find(query).to_list():
                stored[tuple(getattr(doc, f) for f in index_fields)] = doc

        replaced = 0
        if by_key:
            async with BulkWriter(object_class=resource) as writer:
                for key, doc in by_key.items():
                    if (existing := stored.get(key)) is None:
                        await resource.insert_one(doc, bulk_writer=writer)
                    else:
                        doc.id = existing.id
                        await doc.replace(bulk_writer=writer)
                        replaced += 1
        return UpsertManyResultModel(
            result=list(by_key.values()),
            inserted=len(by_key) - replaced,
            replaced=replaced,
            success=True,
        )


class Database(_Database): ...
