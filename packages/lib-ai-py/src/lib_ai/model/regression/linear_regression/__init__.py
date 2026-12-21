from lib_shared.core.utils.base_model.base_model import BaseModel

from lib_ai.model.regression.base_regression import BaseRegression
from lib_ai.model.utils.neural_network import NeuralNetwork
from lib_ai.model.utils.neural_network.layer.linear_layer import LinearLayer


class LinearRegressionParams(BaseModel):
    n_in: int


class LinearRegression(
    BaseRegression,
    NeuralNetwork,
):
    def __init__(
        self,
        params: LinearRegressionParams,
    ) -> None:
        # Layers are built from params here, so Trainable.cv/optimize can rebuild instances.
        super().__init__(
            params=params,
            layers=[LinearLayer(n_in=params.n_in, n_out=1)],
        )
