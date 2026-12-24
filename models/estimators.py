"""The model types DLinePressureRatePrediction can train, each with its own search grid.

A spec says how to build an unfitted estimator, which hyperparameters to grid-search, how to
read native feature importances (if the model has any) and how MLflow should save it.
"""

from collections.abc import Callable
from dataclasses import dataclass

import pandas as pd
from sklearn.base import BaseEstimator
from sklearn.compose import TransformedTargetRegressor
from sklearn.ensemble import RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVR
from xgboost import XGBRegressor


@dataclass(frozen=True)
class EstimatorSpec:
    name: str  # CLI value, MLflow tag and registered-model suffix
    label: str  # human-readable, for charts and logs
    build: Callable[[int], BaseEstimator]  # random_state -> unfitted estimator
    param_grid: dict | list[dict]
    # MLflow flavor to save with: "sklearn" (skops) or "xgboost" (native booster format).
    mlflow_flavor: str = "sklearn"
    # Types skops can't verify on its own; only types this code builds belong here.
    skops_trusted_types: tuple[str, ...] = ()
    # (fitted estimator, input columns) -> importance per feature; None if the model has none.
    native_importances: Callable[[BaseEstimator, list[str]], pd.Series] | None = None
    native_importance_label: str = ""


# ---- random forest ------------------------------------------------------------------------


def _random_forest(random_state: int) -> Pipeline:
    # Many players skip some drills. Imputing inside the pipeline keeps each CV fold's medians
    # out of its validation rows; the indicators let the forest use "skipped" as a signal.
    return Pipeline(
        [
            ("impute", SimpleImputer(strategy="median", add_indicator=True)),
            ("forest", RandomForestRegressor(random_state=random_state)),
        ]
    )


def _random_forest_importances(pipeline: Pipeline, columns: list[str]) -> pd.Series:
    names = pipeline.named_steps["impute"].get_feature_names_out(columns)
    return pd.Series(pipeline.named_steps["forest"].feature_importances_, index=names)


RANDOM_FOREST = EstimatorSpec(
    name="random_forest",
    label="Random forest",
    build=_random_forest,
    param_grid={
        "forest__n_estimators": [200, 500],
        "forest__max_depth": [None, 3, 5],
        "forest__min_samples_leaf": [1, 3, 5, 10],
        "forest__max_features": [1.0, 0.5, "sqrt"],
    },
    skops_trusted_types=("numpy.dtype", "sklearn.tree._tree.Tree"),
    native_importances=_random_forest_importances,
    native_importance_label="mean decrease in impurity",
)


# ---- XGBoost ------------------------------------------------------------------------------


def _xgboost(random_state: int) -> XGBRegressor:
    # XGBoost routes missing values down a learned default branch, so skipped drills need no
    # imputation. One thread per model: the grid search already runs fits in parallel.
    return XGBRegressor(
        objective="reg:squarederror",
        tree_method="hist",
        importance_type="gain",
        n_jobs=1,
        random_state=random_state,
    )


def _xgboost_importances(model: XGBRegressor, columns: list[str]) -> pd.Series:
    return pd.Series(model.feature_importances_, index=columns)


XGBOOST = EstimatorSpec(
    name="xgboost",
    label="XGBoost",
    build=_xgboost,
    # Shallow trees and strong regularization: there are only ~60 players.
    param_grid={
        "n_estimators": [200, 500],
        "max_depth": [1, 2, 3],
        "learning_rate": [0.01, 0.03, 0.1],
        "subsample": [0.7],
        "min_child_weight": [3, 5, 10],
        "reg_lambda": [1.0, 10.0, 30.0],
    },
    mlflow_flavor="xgboost",
    native_importances=_xgboost_importances,
    native_importance_label="share of total gain",
)


# ---- support vector regression ------------------------------------------------------------


def _svr(random_state: int) -> TransformedTargetRegressor:
    # SVR needs complete, standardized inputs. The target is standardized too, so epsilon and
    # C are on a sensible scale: raw pressure rates (SD ~0.036) sit inside SVR's default
    # epsilon of 0.1, which would make it predict a constant. SVR itself is deterministic.
    del random_state
    return TransformedTargetRegressor(
        regressor=Pipeline(
            [
                ("impute", SimpleImputer(strategy="median", add_indicator=True)),
                ("scale", StandardScaler()),
                ("svr", SVR()),
            ]
        ),
        transformer=StandardScaler(),
    )


# Epsilon is in target standard deviations (the target is standardized), so 1.0 ignores errors
# under one SD; large values make the model lean hard toward the mean.
_SVR_SHARED = {
    "regressor__svr__C": [0.3, 1.0, 3.0, 10.0, 30.0, 100.0],
    "regressor__svr__epsilon": [0.1, 0.3, 0.5, 0.7, 1.0],
}

SVR_SPEC = EstimatorSpec(
    name="svr",
    label="SVR",
    build=_svr,
    param_grid=[
        {
            "regressor__svr__kernel": ["rbf"],
            "regressor__svr__gamma": ["scale", 0.001, 0.003, 0.01, 0.03],
            **_SVR_SHARED,
        },
        {"regressor__svr__kernel": ["linear"], **_SVR_SHARED},
    ],
    skops_trusted_types=("numpy.dtype",),
)


ESTIMATORS: dict[str, EstimatorSpec] = {
    spec.name: spec for spec in (RANDOM_FOREST, XGBOOST, SVR_SPEC)
}
