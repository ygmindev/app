from __future__ import annotations

from typing import Any, Sequence

import torch
from accelerate import Accelerator
from lib_shared.core.utils.base_model.base_model import BaseModel
from lib_shared.core.utils.get_item import get_item
from lib_shared.core.utils.logger.logger import logger
from torch.optim.adam import Adam
from torch.optim.lr_scheduler import ReduceLROnPlateau
from torch.optim.sgd import SGD

from lib_ai.core.utils.batch import batch
from lib_ai.core.utils.get_device import get_device
from lib_ai.data.matrix_data import MatrixData
from lib_ai.dataset.xy_dataset.xy_dataset import XYDataset
from lib_ai.model.trainable import Trainable
from lib_ai.model.trainable.constants import Optimizer
from lib_ai.model.utils.early_stopping import EarlyStopping
from lib_ai.model.utils.neural_network.layer.base_layer import BaseLayer
from lib_ai.scoring.constants import ScoringMode

accelerator = Accelerator()


class NeuralNetworkParams(BaseModel):
    layers: Sequence[BaseLayer]
    is_classification: bool = False


class NeuralNetworkFitParams(BaseModel):
    n_epochs: int = 1000
    optimizer: Optimizer = Optimizer.SGD
    scoring_mode: ScoringMode = ScoringMode.MIN


class _Module(torch.nn.Module):
    def __init__(self, params: NeuralNetworkParams) -> None:
        super().__init__()
        layers = get_item(params, "layers")
        device = get_device()
        self._layers = torch.nn.Sequential(*list(map(lambda x: x.layer, layers))).to(
            device
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self._layers(x)


class NeuralNetwork[
    TFit: NeuralNetworkFitParams,
    TEval,
    TPred,
](
    Trainable[
        NeuralNetworkParams,
        TFit,
        TEval,
        TPred,
        MatrixData,
        MatrixData,
    ],
):
    def __init__(self, params: NeuralNetworkParams) -> None:
        super().__init__(params=params)
        self._module = accelerator.prepare(_Module(params=params))
        self._is_classification = get_item(params, "is_classification", False)

    def predict(
        self,
        data: MatrixData,
        params: TPred | None = None,
    ) -> MatrixData:
        y_pred = self.predict_probability(data)
        if self._is_classification:
            return MatrixData(data=y_pred.to_tensor().argmax(dim=1))
        return y_pred

    def predict_probability(
        self,
        data: MatrixData,
        params: TPred | None = None,
    ) -> MatrixData:
        self._module.train(mode=False)
        return MatrixData(data=self._module(data.to_tensor()))

    def fit(
        self,
        dataset: XYDataset[MatrixData, MatrixData],
        params: TFit | None = None,
    ) -> None:
        objective = self.objective

        n_epochs = get_item(params, "n_epochs", 1000)
        optimizer_type = get_item(params, "optimizer", Optimizer.SGD)
        scoring_mode = get_item(params, "scoring_mode", ScoringMode.MIN)

        self._module.train(mode=True)
        weights = self._module.parameters()

        match optimizer_type:
            case Optimizer.ADAM:
                optimizer: Any = Adam(weights, lr=1e-1)
            case Optimizer.SGD:
                optimizer = SGD(weights, lr=1e-1)
            case _:
                optimizer = Adam(weights, lr=1e-1)

        scheduler = ReduceLROnPlateau(
            optimizer,
            mode="min" if scoring_mode == ScoringMode.MIN else "max",
            patience=100,
            threshold=5,
            factor=1e-1,
        )

        optimizer, scheduler = accelerator.prepare(optimizer, scheduler)
        early_stopping = EarlyStopping(scoring_mode=scoring_mode)

        for epoch in range(n_epochs):
            loss = 0.0
            for batchset in batch(
                data=dataset,
                batch_size=int(len(dataset) / 5),
            ):
                x, y = batchset.x.to_tensor(), batchset.y
                y_pred = self._module(x)
                optimizer.zero_grad()
                if objective is not None and y is not None:
                    loss = objective(MatrixData(data=y_pred), y)
                optimizer.step()

                if early_stopping.is_improved(score=loss):
                    self.evaluate(batchset)

            scheduler.step(loss)

            if early_stopping.stop(score=loss):
                logger.debug(f"Early stopping after {epoch} epochs")
                break
