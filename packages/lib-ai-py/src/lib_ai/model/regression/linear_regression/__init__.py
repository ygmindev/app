from lib_shared.core.utils.base_model.base_model import BaseModel
from lib_shared.core.utils.get_item import get_item
from lib_shared.core.utils.merge import merge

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
        n_in = get_item(params, "n_in")
        super().__init__(
            params=merge(
                params,
                {
                    "layers": [
                        LinearLayer(n_in=n_in, n_out=1),
                    ]
                },
            )
        )
