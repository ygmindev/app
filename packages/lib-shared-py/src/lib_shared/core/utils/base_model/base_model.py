from typing import Any, Self

from lib_shared.core.utils.base_model.constants import ExportMode
from lib_shared.core.utils.merge.constants import MergeStrategy
from pydantic import BaseModel as PydanticBaseClass
from pydantic import ConfigDict

_MODEL_REGISTRY: dict[str, type["_BaseModel"]] = {}


class _BaseModel(PydanticBaseClass):
    model_config = ConfigDict(
        arbitrary_types_allowed=True,
        extra="ignore",
        populate_by_name=True,
        revalidate_instances="never",
        str_strip_whitespace=False,
        use_enum_values=True,
    )

    @classmethod
    def __pydantic_init_subclass__(cls, **kwargs: Any) -> None:
        super().__pydantic_init_subclass__(**kwargs)
        _MODEL_REGISTRY[cls.__name__] = cls

    @classmethod
    def registry(cls) -> dict[str, type["_BaseModel"]]:
        return _MODEL_REGISTRY

    @classmethod
    def rebuild(cls) -> None:
        for model_cls in _MODEL_REGISTRY.values():
            model_cls.model_rebuild(_types_namespace=_MODEL_REGISTRY, force=True)

    def clone(self, **kwargs: Any) -> Self:
        return self.model_copy(update=kwargs)

    def update(
        self,
        value: Self,
        is_inplace: bool = False,
        merge_strategy: MergeStrategy | None = None,
    ) -> Self:
        if is_inplace:
            for k, v in value:
                if hasattr(self, k):
                    current = getattr(self, k)
                    merged = self._merge(current, v, merge_strategy=merge_strategy)
                    setattr(self, k, merged)
            return self

        result = {}
        for k, v in value:
            if hasattr(self, k):
                current = getattr(self, k)
                result[k] = self._merge(current, v, merge_strategy=merge_strategy)

        return self.clone(**result)

    def _merge(
        self,
        current: Any,
        new: Any,
        merge_strategy: MergeStrategy | None = None,
    ) -> Any:
        if isinstance(current, list) and isinstance(new, list):
            match merge_strategy:
                case MergeStrategy.DEEP_APPEND:
                    return current + new
                case MergeStrategy.DEEP_PREPEND:
                    return new + current
            return new
        return new

    @classmethod
    def from_dict(
        cls: type[Self],
        data: dict[str, Any],
    ) -> Self:
        return cls.model_validate(data)

    def to_dict(
        self,
        mode: ExportMode = ExportMode.JSON,
        exclude: set[str] | None = None,
        exclude_none: bool = False,
    ) -> dict[str, Any]:
        return self.model_dump(
            mode=mode.value,
            exclude=exclude,
            exclude_none=exclude_none,
        )


class BaseModel(_BaseModel): ...
