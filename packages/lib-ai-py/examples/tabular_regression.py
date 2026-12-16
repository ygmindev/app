"""Tabular regression benchmark: GBDTs vs Linear, Random Forest, SVR, and MLP.

Uses scikit-learn's built-in diabetes dataset wrapped in `TableData` -> `XYDataset`,
tunes seven regression models via `Trainable.optimize` (5-fold CV), refits each on
`train_val`, evaluates on the held-out `test` set, and prints a pandas DataFrame
comparing all models.

Run:
    run rp --app=lib_ai --patterns="examples/tabular_regression.py"
"""

from __future__ import annotations

import math

import numpy as np
import pandas as pd
from sklearn.datasets import load_diabetes

from lib_ai.core.utils.kfold.kfold import KfoldParams
from lib_ai.data.table_data import TableData
from lib_ai.dataset.xy_dataset.xy_dataset import XYDataset
from lib_ai.model.regression.catboost_regression import (
    CatboostRegression,
    CatboostRegressionParams,
)
from lib_ai.model.regression.elastic_net_regression import (
    ElasticNetRegression,
    ElasticNetRegressionParams,
)
from lib_ai.model.regression.extra_trees_regression import (
    ExtraTreesRegression,
    ExtraTreesRegressionParams,
)
from lib_ai.model.regression.gaussian_process_regression import (
    GaussianProcessRegression,
    GaussianProcessRegressionParams,
)
from lib_ai.model.regression.lightgbm_regression import (
    LightgbmRegression,
    LightgbmRegressionParams,
)
from lib_ai.model.regression.mlp_regression import (
    MlpRegression,
    MlpRegressionParams,
)
from lib_ai.model.regression.random_forest_regression import (
    RandomForestRegression,
    RandomForestRegressionParams,
)
from lib_ai.model.regression.ridge_regression import (
    RidgeRegression,
    RidgeRegressionParams,
)
from lib_ai.model.regression.svr_regression import (
    SvrRegression,
    SvrRegressionParams,
)
from lib_ai.model.regression.xgboost_regression import (
    XgboostRegression,
    XgboostRegressionParams,
)
from lib_ai.optimize.utils.optimize.constants import OptimizeSpaceDistribution
from lib_ai.optimize.utils.optimize.optimize import (
    OptimizeParams,
    OptimizeSpaceMinMaxParams,
    OptimizeSpaceOptionsParams,
    OptimizeSpaceQMinMaxParams,
)

def main() -> None:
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

    y_test = test.y.to_numpy().reshape(-1)
    y_test_var = float(np.var(y_test))

    kfold_params = KfoldParams(n_splits=5, is_shuffle=True, random_state=42)

    experiments = [
        (
            "xgboost",
            XgboostRegression(params=XgboostRegressionParams(subsample=0.8)),
            OptimizeParams(
                n_trials=15,
                random_seed=42,
                spaces=[
                    {
                        "learning_rate": (
                            OptimizeSpaceDistribution.OPTIONS,
                            OptimizeSpaceOptionsParams(options=[0.01, 0.03, 0.05, 0.1]),
                        ),
                        "max_depth": (
                            OptimizeSpaceDistribution.Q_UNIFORM,
                            OptimizeSpaceQMinMaxParams(lower=2, upper=6),
                        ),
                        "n_estimators": (
                            OptimizeSpaceDistribution.Q_UNIFORM,
                            OptimizeSpaceQMinMaxParams(lower=30, upper=150, q=10),
                        ),
                        "subsample": (
                            OptimizeSpaceDistribution.UNIFORM,
                            OptimizeSpaceMinMaxParams(lower=0.6, upper=1.0),
                        ),
                    }
                ],
            ),
        ),
        (
            "catboost",
            CatboostRegression(params=CatboostRegressionParams(random_seed=42)),
            OptimizeParams(
                n_trials=15,
                random_seed=42,
                spaces=[
                    {
                        "learning_rate": (
                            OptimizeSpaceDistribution.OPTIONS,
                            OptimizeSpaceOptionsParams(options=[0.01, 0.03, 0.05, 0.1]),
                        ),
                        "depth": (
                            OptimizeSpaceDistribution.Q_UNIFORM,
                            OptimizeSpaceQMinMaxParams(lower=3, upper=7),
                        ),
                        "iterations": (
                            OptimizeSpaceDistribution.Q_UNIFORM,
                            OptimizeSpaceQMinMaxParams(lower=100, upper=500, q=50),
                        ),
                    }
                ],
            ),
        ),
        (
            "lightgbm",
            LightgbmRegression(params=LightgbmRegressionParams(random_state=42)),
            OptimizeParams(
                n_trials=15,
                random_seed=42,
                spaces=[
                    {
                        "learning_rate": (
                            OptimizeSpaceDistribution.OPTIONS,
                            OptimizeSpaceOptionsParams(options=[0.01, 0.03, 0.05, 0.1]),
                        ),
                        "num_leaves": (
                            OptimizeSpaceDistribution.Q_UNIFORM,
                            OptimizeSpaceQMinMaxParams(lower=5, upper=31),
                        ),
                        "n_estimators": (
                            OptimizeSpaceDistribution.Q_UNIFORM,
                            OptimizeSpaceQMinMaxParams(lower=50, upper=200, q=25),
                        ),
                        "subsample": (
                            OptimizeSpaceDistribution.UNIFORM,
                            OptimizeSpaceMinMaxParams(lower=0.6, upper=1.0),
                        ),
                    }
                ],
            ),
        ),
        (
            "ridge",
            RidgeRegression(params=RidgeRegressionParams()),
            OptimizeParams(
                n_trials=15,
                random_seed=42,
                spaces=[
                    {
                        "alpha": (
                            OptimizeSpaceDistribution.OPTIONS,
                            OptimizeSpaceOptionsParams(
                                options=[0.01, 0.1, 1.0, 5.0, 10.0, 25.0, 50.0, 100.0]
                            ),
                        ),
                    }
                ],
            ),
        ),
        (
            "random_forest",
            RandomForestRegression(
                params=RandomForestRegressionParams(random_state=42)
            ),
            OptimizeParams(
                n_trials=15,
                random_seed=42,
                spaces=[
                    {
                        "n_estimators": (
                            OptimizeSpaceDistribution.Q_UNIFORM,
                            OptimizeSpaceQMinMaxParams(lower=100, upper=300, q=50),
                        ),
                        "max_depth": (
                            OptimizeSpaceDistribution.OPTIONS,
                            OptimizeSpaceOptionsParams(options=[4, 6, 10, None]),
                        ),
                        "min_samples_leaf": (
                            OptimizeSpaceDistribution.Q_UNIFORM,
                            OptimizeSpaceQMinMaxParams(lower=1, upper=8),
                        ),
                        "max_features": (
                            OptimizeSpaceDistribution.OPTIONS,
                            OptimizeSpaceOptionsParams(options=[0.5, 0.7, 1.0]),
                        ),
                    }
                ],
            ),
        ),
        (
            "svr",
            SvrRegression(params=SvrRegressionParams()),
            OptimizeParams(
                n_trials=15,
                random_seed=42,
                spaces=[
                    {
                        "c": (
                            OptimizeSpaceDistribution.OPTIONS,
                            OptimizeSpaceOptionsParams(
                                options=[1.0, 5.0, 10.0, 30.0, 100.0, 300.0]
                            ),
                        ),
                        "epsilon": (
                            OptimizeSpaceDistribution.OPTIONS,
                            OptimizeSpaceOptionsParams(options=[0.1, 1.0, 5.0, 10.0]),
                        ),
                        "gamma": (
                            OptimizeSpaceDistribution.OPTIONS,
                            OptimizeSpaceOptionsParams(
                                options=["scale", 0.01, 0.03, 0.1]
                            ),
                        ),
                    }
                ],
            ),
        ),
        (
            "mlp",
            MlpRegression(params=MlpRegressionParams(max_iter=1500, random_state=42)),
            OptimizeParams(
                n_trials=15,
                random_seed=42,
                spaces=[
                    {
                        "hidden_layer_sizes": (
                            OptimizeSpaceDistribution.OPTIONS,
                            OptimizeSpaceOptionsParams(
                                options=[(32,), (64,), (64, 32), (128, 64)]
                            ),
                        ),
                        "alpha": (
                            OptimizeSpaceDistribution.OPTIONS,
                            OptimizeSpaceOptionsParams(
                                options=[1e-3, 1e-2, 1e-1, 1.0, 10.0]
                            ),
                        ),
                        "learning_rate_init": (
                            OptimizeSpaceDistribution.OPTIONS,
                            OptimizeSpaceOptionsParams(options=[1e-3, 3e-3, 1e-2]),
                        ),
                    }
                ],
            ),
        ),
        (
            "elastic_net",
            ElasticNetRegression(params=ElasticNetRegressionParams(random_state=42)),
            OptimizeParams(
                n_trials=15,
                random_seed=42,
                spaces=[
                    {
                        "alpha": (
                            OptimizeSpaceDistribution.OPTIONS,
                            OptimizeSpaceOptionsParams(
                                options=[0.01, 0.05, 0.1, 0.5, 1.0, 5.0]
                            ),
                        ),
                        "l1_ratio": (
                            OptimizeSpaceDistribution.UNIFORM,
                            OptimizeSpaceMinMaxParams(lower=0.05, upper=0.95),
                        ),
                    }
                ],
            ),
        ),
        (
            "extra_trees",
            ExtraTreesRegression(params=ExtraTreesRegressionParams(random_state=42)),
            OptimizeParams(
                n_trials=15,
                random_seed=42,
                spaces=[
                    {
                        "n_estimators": (
                            OptimizeSpaceDistribution.Q_UNIFORM,
                            OptimizeSpaceQMinMaxParams(lower=100, upper=300, q=50),
                        ),
                        "max_depth": (
                            OptimizeSpaceDistribution.OPTIONS,
                            OptimizeSpaceOptionsParams(options=[4, 6, 10, None]),
                        ),
                        "min_samples_leaf": (
                            OptimizeSpaceDistribution.Q_UNIFORM,
                            OptimizeSpaceQMinMaxParams(lower=1, upper=8),
                        ),
                        "max_features": (
                            OptimizeSpaceDistribution.OPTIONS,
                            OptimizeSpaceOptionsParams(options=[0.5, 0.7, 1.0]),
                        ),
                    }
                ],
            ),
        ),
        (
            "gaussian_process",
            GaussianProcessRegression(
                params=GaussianProcessRegressionParams(random_state=42)
            ),
            OptimizeParams(
                n_trials=10,
                random_seed=42,
                spaces=[
                    {
                        "kernel": (
                            OptimizeSpaceDistribution.OPTIONS,
                            OptimizeSpaceOptionsParams(options=["rbf", "matern"]),
                        ),
                        "length_scale": (
                            OptimizeSpaceDistribution.OPTIONS,
                            OptimizeSpaceOptionsParams(options=[0.5, 1.0, 2.0, 5.0]),
                        ),
                        "noise_level": (
                            OptimizeSpaceDistribution.OPTIONS,
                            OptimizeSpaceOptionsParams(options=[0.1, 0.5, 1.0]),
                        ),
                    }
                ],
            ),
        ),
    ]

    rows: dict[str, dict[str, float]] = {}
    for name, model, optimize_params in experiments:
        print(f"Optimizing {name} (5-fold CV)...")
        opt_result = model.optimize(
            dataset=train_val,
            optimize_params=optimize_params,
            kfold_params=kfold_params,
        )
        print(f"  Best params: {opt_result.best_params}")

        model.fit(dataset=train_val)
        test_mse = model.evaluate(dataset=test).scores["mse"]
        rows[name] = {
            "cv_mse": opt_result.best_score,
            "cv_rmse": math.sqrt(opt_result.best_score),
            "test_mse": test_mse,
            "test_rmse": math.sqrt(test_mse),
            "test_r2": 1.0 - test_mse / y_test_var,
        }

    results_df = pd.DataFrame.from_dict(rows, orient="index").sort_values("cv_mse")
    results_df.index.name = "model"
    print("\nModel comparison (sorted by cv_mse):")
    print(results_df.to_string(float_format=lambda v: f"{v:.3f}"))

if __name__ == "__main__":
    main()
