from typing import get_type_hints

from lib_shared.core.utils.base_model.base_model import BaseModel


class _RegisteredModel(BaseModel):
    value: int = 0


def test_subclasses_are_registered() -> None:
    assert BaseModel.registry()["_RegisteredModel"] is _RegisteredModel


def test_registry_is_not_part_of_model_type_hints() -> None:
    hints = get_type_hints(_RegisteredModel)
    assert "value" in hints
    assert not any("registry" in name.lower() for name in hints)
