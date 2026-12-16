from torch.nn import LogSoftmax

from lib_ai.model.utils.neural_network.layer.base_layer import BaseLayer


class SoftmaxLayer(BaseLayer):
    def __init__(self) -> None:
        self._layer = LogSoftmax(dim=1)
