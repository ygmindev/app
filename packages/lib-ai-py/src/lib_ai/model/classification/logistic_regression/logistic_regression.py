from lib_shared.core.utils.base_model.base_model import BaseModel

from lib_ai.model.classification.base_classification import BaseClassification
from lib_ai.model.utils.neural_network import NeuralNetwork
from lib_ai.model.utils.neural_network.layer.linear_layer import LinearLayer
from lib_ai.model.utils.neural_network.layer.softmax_layer import SoftmaxLayer


class LogisticRegressionParams(BaseModel):
    n_in: int
    n_classes: int


class LogisticRegression(
    BaseClassification,
    NeuralNetwork,
):
    def __init__(
        self,
        params: LogisticRegressionParams,
    ) -> None:
        # Layers are built from params here, so Trainable.cv/optimize can rebuild instances.
        super().__init__(
            params=params,
            layers=[
                LinearLayer(n_in=params.n_in, n_out=params.n_classes),
                SoftmaxLayer(),
            ],
            is_classification=True,
        )
