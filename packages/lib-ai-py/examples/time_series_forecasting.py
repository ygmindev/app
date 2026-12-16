"""Time series forecasting benchmark: 10 regression models + naive baseline.

Generates a synthetic daily time series (trend + weekly/annual seasonality + AR(1)
noise), wraps it in `TimeSeriesData`, engineers strictly causal lag/rolling/diff
features (no leakage from time t), splits chronologically into train+val (80%)
and held-out future test (20%), tunes all 10 regression models via
`Trainable.optimize` (5-fold chronological CV), refits on `train_val`, evaluates
on `test`, and prints a pandas DataFrame comparing every model.

Run:
    run rp --app=lib_ai --patterns="examples/time_series_forecasting.py"
"""

from __future__ import annotations

import math
from datetime import date, timedelta

import numpy as np
import pandas as pd

from lib_ai.core.utils.kfold.kfold import KfoldParams
from lib_ai.data.time_series_data import TimeSeriesData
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

def _generate_daily_series(n_days: int = 365, seed: int = 42) -> TimeSeriesData:
    rng = np.random.default_rng(seed)
    start = date(2025, 1, 1)
    dates = [start + timedelta(days=i) for i in range(n_days)]
    t = np.arange(n_days, dtype=np.float64)

    trend = 0.05 * t
    weekly = 3.0 * np.sin(2.0 * np.pi * t / 7.0)
    annual = 8.0 * np.sin(2.0 * np.pi * t / 365.0)
    noise = np.zeros(n_days, dtype=np.float64)
    eps = rng.normal(0.0, 0.8, size=n_days)
    for i in range(1, n_days):
        noise[i] = 0.6 * noise[i - 1] + eps[i]

    value = 100.0 + trend + weekly + annual + noise
    return TimeSeriesData.from_dict(
        {"date": dates, "value": value.tolist()},
        time_column="date",
    )

def main() -> None:
    raw_ts = _generate_daily_series(n_days=365, seed=42)
    ts = (
        raw_ts.lag(periods=[1, 2, 3, 7, 14], columns=["value"])
        .rolling(window_size=7, agg="mean", columns=["value_lag_1"])
        .diff(periods=1, columns=["value_lag_1"])
        .drop_na()
    )
    feature_cols = [c for c in ts.value_columns if c != "value"]
    print(
        f"Prepared TimeSeriesData: shape={ts.shape}, "
        f"range={ts.start_time}..{ts.end_time}"
    )
    print(f"Features: {feature_cols}")

    train_val_ts, test_ts = ts.split(size=0.8, is_shuffle=False)
    print(
        f"Chronological split: "
        f"train_val={len(train_val_ts)} "
        f"({train_val_ts.start_time}..{train_val_ts.end_time}), "
        f"test={len(test_ts)} ({test_ts.start_time}..{test_ts.end_time})\n"
    )

    train_val = XYDataset(
        x=train_val_ts.to_matrix(columns=feature_cols),
        y=train_val_ts.to_matrix(columns=["value"]),
    )
    test = XYDataset(
        x=test_ts.to_matrix(columns=feature_cols),
        y=test_ts.to_matrix(columns=["value"]),
    )

    y_test = test.y.to_numpy().reshape(-1)
    y_test_var = float(np.var(y_test))

    kfold_params = KfoldParams(n_splits=5, is_shuffle=False)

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
                            OptimizeSpaceOptionsParams(options=[0.05, 0.1, 0.5, 1.0]),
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
                n_trials=10,
                random_seed=42,
                spaces=[
                    {
                        "hidden_layer_sizes": (
                            OptimizeSpaceDistribution.OPTIONS,
                            OptimizeSpaceOptionsParams(
                                options=[(32,), (64,), (64, 32)]
                            ),
                        ),
                        "alpha": (
                            OptimizeSpaceDistribution.OPTIONS,
                            OptimizeSpaceOptionsParams(options=[1e-3, 1e-2, 1e-1, 1.0]),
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
    naive_tv_pred = train_val_ts.data["value_lag_1"].to_numpy()
    naive_tv_true = train_val_ts.data["value"].to_numpy()
    naive_te_pred = test_ts.data["value_lag_1"].to_numpy()
    naive_cv_mse = float(np.mean((naive_tv_pred - naive_tv_true) ** 2))
    naive_te_mse = float(np.mean((naive_te_pred - y_test) ** 2))
    rows["naive_lag1"] = {
        "cv_mse": naive_cv_mse,
        "cv_rmse": math.sqrt(naive_cv_mse),
        "test_mse": naive_te_mse,
        "test_rmse": math.sqrt(naive_te_mse),
        "test_mae": float(np.mean(np.abs(naive_te_pred - y_test))),
        "test_r2": 1.0 - naive_te_mse / y_test_var,
    }

    for name, model, optimize_params in experiments:
        print(f"Optimizing {name} (5-fold chronological CV)...")
        opt_result = model.optimize(
            dataset=train_val,
            optimize_params=optimize_params,
            kfold_params=kfold_params,
        )
        print(f"  Best params: {opt_result.best_params}")

        model.fit(dataset=train_val)
        y_pred = model.predict(test.x).to_numpy().reshape(-1)
        test_mse = float(np.mean((y_pred - y_test) ** 2))
        rows[name] = {
            "cv_mse": opt_result.best_score,
            "cv_rmse": math.sqrt(opt_result.best_score),
            "test_mse": test_mse,
            "test_rmse": math.sqrt(test_mse),
            "test_mae": float(np.mean(np.abs(y_pred - y_test))),
            "test_r2": 1.0 - test_mse / y_test_var,
        }

    results_df = pd.DataFrame.from_dict(rows, orient="index").sort_values("cv_mse")
    results_df.index.name = "model"
    print("\nTime series 1-step-ahead comparison (sorted by cv_mse):")
    print(results_df.to_string(float_format=lambda v: f"{v:.3f}"))

if __name__ == "__main__":
    main()
