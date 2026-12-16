from abc import ABC

from torch.nn import Module


class BaseLayer(ABC):
    _layer: Module

    @property
    def layer(self) -> Module:
        return self._layer
