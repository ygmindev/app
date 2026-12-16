"""Mitra-v2 tabular foundation model example: 5-fold CV comparison / test.

Uses scikit-learn's diabetes dataset. Mitra-v2 is pretrained and has no
hyperparameters to tune here: each `predict` call runs a bagged fine-tune of
the checkpoint on the training rows.

- On CUDA: compares Mitra-v2 (8 bag folds) against a LightGBM baseline with
  5-fold CV, refits the winner on train+val, and reports held-out test MSE.
- On CPU: scales down to a fast smoke-test (2 bag folds, `MITRA_FT_STEPS=2` if
  unset, skipping outer 5-fold CV) and compares both directly on train_val -> test.

Requirements:
    - the `mitra` extra of lib-ai (`uv sync --extra mitra`)
    - mitra-finetune (see the install notes in `mitra_regression.py`)

Run:
    run rp --app=lib_ai --patterns="examples/mitra_regression.py"
"""

from __future__ import annotations

import math
import os

import torch
from sklearn.datasets import load_diabetes

from lib_ai.core.utils.kfold.kfold import KfoldParams
from lib_ai.data.table_data import TableData
from lib_ai.dataset.xy_dataset.xy_dataset import XYDataset
from lib_ai.model.foundation.tabular.mitra_regression.mitra_regression import (
    MitraRegression,
    MitraRegressionParams,
)
from lib_ai.model.regression.lightgbm_regression.lightgbm_regression import (
    LightgbmRegression,
    LightgbmRegressionParams,
)

def main() -> None:
    has_cuda = torch.cuda.is_available()
    if not has_cuda:
        os.environ.setdefault("MITRA_FT_STEPS", "2")
        print(
            "No CUDA GPU detected: running CPU smoke-test "
            f"(num_bag_folds=2, MITRA_FT_STEPS={os.environ['MITRA_FT_STEPS']}, "
            "skipping outer 5-fold CV).\n"
        )

    bunch = load_diabetes()
    feature_names = list(bunch.feature_names)
    columns = {
        name: bunch.data[:, idx].tolist() for idx, name in enumerate(feature_names)
    }
    columns["target"] = bunch.target.tolist()
    table = TableData.from_dict(columns)
    print(f"Loaded diabetes dataset: shape={table.shape}")

    dataset = XYDataset(
        x=table.to_matrix(columns=feature_names),
        y=table.to_matrix(columns=["target"]),
    )
    train_val, test = dataset.split(size=0.8, is_shuffle=True, random_seed=42)
    print(f"Split: train_val={len(train_val)} rows, test={len(test)} rows\n")

    candidates = {
        "mitra_v2": MitraRegression(
            params=MitraRegressionParams(
                num_bag_folds=8 if has_cuda else 2,
                random_state=42,
            ),
        ),
        "lightgbm": LightgbmRegression(
            params=LightgbmRegressionParams(
                learning_rate=0.03,
                num_leaves=7,
                n_estimators=150,
                subsample=0.8,
            ),
        ),
    }

    if has_cuda:
        kfold_params = KfoldParams(n_splits=5, is_shuffle=True, random_state=42)
        cv_results = {}
        print("Running 5-fold CV...")
        for name, model in candidates.items():
            cv_results[name] = model.cv(dataset=train_val, kfold_params=kfold_params)
            cv_mse = cv_results[name].average
            print(
                f"  {name:<9} -> 5-fold CV MSE={cv_mse:.2f} "
                f"(RMSE={math.sqrt(cv_mse):.2f})"
            )

        best_name = min(cv_results, key=lambda name: cv_results[name].average)
        print(f"\nBest by CV: {best_name}")

        final_model = candidates[best_name]
        final_model.fit(dataset=train_val)
        test_mse = final_model.evaluate(dataset=test).scores["mse"]
        print(
            f"Held-out Test MSE ({best_name}): {test_mse:.2f} "
            f"(RMSE={math.sqrt(test_mse):.2f})"
        )
    else:
        print("Evaluating on held-out test set...")
        for name, model in candidates.items():
            model.fit(dataset=train_val)
            test_mse = model.evaluate(dataset=test).scores["mse"]
            print(
                f"  {name:<9} -> Held-out Test MSE={test_mse:.2f} "
                f"(RMSE={math.sqrt(test_mse):.2f})"
            )

if __name__ == "__main__":
    main()
