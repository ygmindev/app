from typing import TypedDict, Unpack

from torch.nn import Linear

from lib_ai.model.utils.neural_network.layer.base_layer import BaseLayer


class LinearLayerParams(TypedDict):
    n_in: int
    n_out: int


class LinearLayer(BaseLayer):
    def __init__(self, **params: Unpack[LinearLayerParams]) -> None:
        self._layer = Linear(
            in_features=params["n_in"],
            out_features=params["n_out"],
        )
