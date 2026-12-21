from __future__ import annotations

import functools
import importlib
from pathlib import Path

import numpy as np
import pandas as pd
import torch

from lib_ai.model.foundation.tabular.base_tabular_foundation import (
    BaseTabularFoundation,
    BaseTabularFoundationParams,
)

MITRA_REGRESSOR_CHECKPOINT = "autogluon/mitra-regressor-2"


class MitraRegressionParams(BaseTabularFoundationParams):
    """
    Settings for the Mitra-v2 regressor.

    `checkpoint` is a Hugging Face repo id or a local directory containing
    `config.json` and `model.safetensors`. `time_limit` caps the bagged
    fine-tune that runs inside every `predict` call.
    """

    checkpoint: str = MITRA_REGRESSOR_CHECKPOINT
    time_limit: int = 3600
    num_bag_folds: int = 8


@functools.lru_cache(maxsize=4)
def _resolve_checkpoint(checkpoint: str) -> str:
    if Path(checkpoint).is_dir():
        return checkpoint
    from huggingface_hub import snapshot_download

    return snapshot_download(checkpoint)


class MitraRegression(BaseTabularFoundation[MitraRegressionParams]):
    def _predict(
        self,
        x_train: np.ndarray,
        y_train: np.ndarray,
        x_test: np.ndarray,
    ) -> np.ndarray:
        try:
            mitra_finetune_cls = importlib.import_module("mitra_finetune").MitraFinetune
        except ImportError as error:
            raise ImportError(
                "Mitra-v2 needs the mitra-finetune package. Install the `mitra` "
                "extra of lib-ai, then: git clone "
                "https://huggingface.co/autogluon/mitra-finetune && "
                "uv pip install --no-deps ./mitra-finetune"
            ) from error

        params = self.params
        if params is None:
            raise ValueError("MitraRegression requires params")
        device = params.device or ("cuda" if torch.cuda.is_available() else "cpu")
        columns = [f"f{i}" for i in range(x_train.shape[1])]

        model = mitra_finetune_cls(
            checkpoint_dir=_resolve_checkpoint(params.checkpoint),
            problem_type="regression",
            time_limit=params.time_limit,
            device=device,
            random_state=params.random_state,
            num_bag_folds=params.num_bag_folds,
        )
        model.fit(
            pd.DataFrame(x_train, columns=pd.Index(columns)),
            pd.Series(y_train, name="target"),
        )
        return model.predict(pd.DataFrame(x_test, columns=pd.Index(columns)))
