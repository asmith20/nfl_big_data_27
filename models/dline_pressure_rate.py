"""Predict a defensive lineman's NFL pass-rush pressure rate from combine measurables alone.

The target matches the backend's defense leaderboard (src/backend/src/leaderboards/service.py):
pressures / pass-rush snaps over every play in player_play not nullified by penalty, where a
pass-rush snap is a pass play with a measured get-off and a pressure is a play with a
time to pressure.

Three model types are available (see estimators.py): a random forest, XGBoost and support
vector regression. Each is tuned by grid search over K-fold CV and scored by nested CV.

Each run is logged to MLflow (the `mlflow` service in docker-compose.yml by default): parameters,
nested-CV metrics, the grid-search results, feature importances, the training data and the
refit model, which is also registered in the model registry, one registered model per type.

Run `just train-dl-pressure --help` from models/ for options.
"""

import argparse
import json
import os
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

import joblib
import mlflow
import mlflow.data
import mlflow.sklearn
import mlflow.xgboost
import numpy as np
import pandas as pd
from mlflow.models import infer_signature
from sklearn.inspection import permutation_importance
from sklearn.model_selection import GridSearchCV, KFold, cross_validate

from estimators import ESTIMATORS, EstimatorSpec
from plots import plot_feature_importances

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DATA_DIR = REPO_ROOT / "src" / "backend" / "data"
ARTIFACTS_DIR = Path(__file__).resolve().parent / "artifacts"

DEFAULT_TRACKING_URI = os.environ.get("MLFLOW_TRACKING_URI", "http://localhost:5000")
EXPERIMENT_NAME = "dl-pressure-rate"

DL_POSITIONS = ("DE", "DT", "NT")

# Raw combine measurements only. NGS scores are left out: the college production score is not a
# combine metric, and the athleticism score is a composite of the drills already listed here.
COMBINE_FEATURES = [
    "combine_height",
    "combine_weight",
    "hand_size",
    "arm_length",
    "wing_span",
    "ten_yd_split",
    "forty",
    "vertical",
    "broad_jump",
    "three_cone",
    "short_shuttle",
    "bench_reps",
]

FEATURE_LABELS = {
    "combine_height": "Height",
    "combine_weight": "Weight",
    "hand_size": "Hand size",
    "arm_length": "Arm length",
    "wing_span": "Wingspan",
    "ten_yd_split": "10-yard split",
    "forty": "40-yard dash",
    "vertical": "Vertical jump",
    "broad_jump": "Broad jump",
    "three_cone": "3-cone drill",
    "short_shuttle": "Short shuttle",
    "bench_reps": "Bench press reps",
}
# The imputer's "drill was skipped" indicator columns, e.g. missingindicator_forty.
FEATURE_LABELS |= {
    f"missingindicator_{name}": f"{label} skipped" for name, label in FEATURE_LABELS.items()
}

TARGET = "pressure_rate"

SCORING = {
    "rmse": "neg_root_mean_squared_error",
    "mae": "neg_mean_absolute_error",
    "r2": "r2",
}

IMPORTANCE_KINDS = ("auto", "native", "permutation")
PERMUTATION_REPEATS = 30


def registered_model_name(model_type: str) -> str:
    """The registry name for a model type, e.g. dl-pressure-rate-random-forest."""
    return f"{EXPERIMENT_NAME}-{model_type.replace('_', '-')}"


@dataclass
class CVScores:
    """Mean and standard deviation of each metric across the outer folds of nested CV."""

    rmse: tuple[float, float]
    mae: tuple[float, float]
    r2: tuple[float, float]
    baseline_rmse: float  # always predicting the training mean, for comparison
    # Per-outer-fold values, keyed "rmse", "mae", "r2" and "baseline_rmse".
    folds: dict[str, list[float]] = field(default_factory=dict)

    def metrics(self) -> dict[str, float]:
        """Flat metric names and values, for logging."""
        return {
            "nested_cv_rmse": self.rmse[0],
            "nested_cv_rmse_std": self.rmse[1],
            "nested_cv_mae": self.mae[0],
            "nested_cv_mae_std": self.mae[1],
            "nested_cv_r2": self.r2[0],
            "nested_cv_r2_std": self.r2[1],
            "baseline_rmse": self.baseline_rmse,
        }

    def __str__(self) -> str:
        return (
            f"RMSE {self.rmse[0]:.4f} ± {self.rmse[1]:.4f} "
            f"(predict-the-mean baseline {self.baseline_rmse:.4f})\n"
            f"MAE  {self.mae[0]:.4f} ± {self.mae[1]:.4f}\n"
            f"R²   {self.r2[0]:.3f} ± {self.r2[1]:.3f}"
        )


class DLinePressureRatePrediction:
    """A model predicting DL pressure rate from combine metrics.

    `model_type` is one of ESTIMATORS: "random_forest", "xgboost" or "svr". Hyperparameters are
    chosen with a grid search over K-fold CV. `evaluate` wraps that search in an outer K-fold
    loop (nested CV), so its scores come from players the search never saw.
    """

    def __init__(
        self,
        model_type: str = "random_forest",
        data_dir: Path = DEFAULT_DATA_DIR,
        min_pass_rush_snaps: int = 100,
        n_splits: int = 5,
        param_grid: dict | list[dict] | None = None,
        random_state: int = 42,
        n_jobs: int = -1,
    ):
        if model_type not in ESTIMATORS:
            raise ValueError(f"Unknown model_type {model_type!r}; choose from {list(ESTIMATORS)}")
        self.spec: EstimatorSpec = ESTIMATORS[model_type]
        self.data_dir = Path(data_dir)
        self.min_pass_rush_snaps = min_pass_rush_snaps
        self.n_splits = n_splits
        self.param_grid = param_grid or self.spec.param_grid
        self.random_state = random_state
        self.n_jobs = n_jobs

        self.data: pd.DataFrame | None = None
        self.search: GridSearchCV | None = None
        self._permutation: pd.Series | None = None

    @property
    def model_type(self) -> str:
        return self.spec.name

    # ---- data -----------------------------------------------------------------------------

    def load_data(self) -> pd.DataFrame:
        """One row per qualifying DL: combine features, pass-rush snaps, pressures and the rate."""
        players = pd.read_csv(self.data_dir / "players.csv", usecols=["nfl_id", "nfl_position"])
        dl_ids = players.loc[players["nfl_position"].isin(DL_POSITIONS), "nfl_id"]

        plays = pd.read_csv(
            self.data_dir / "player_play.csv",
            usecols=[
                "nfl_id",
                "pass_result",
                "player_get_off",
                "time_to_pressure",
                "play_nullified_by_penalty",
            ],
        )
        plays = plays[plays["nfl_id"].isin(dl_ids) & (plays["play_nullified_by_penalty"] != "Y")]
        rush = (
            plays.assign(
                pass_rush_snap=plays["pass_result"].notna() & plays["player_get_off"].notna(),
                pressure=plays["time_to_pressure"].notna(),
            )
            .groupby("nfl_id")[["pass_rush_snap", "pressure"]]
            .sum()
            .rename(columns={"pass_rush_snap": "pass_rush_snaps", "pressure": "pressures"})
        )
        rush = rush[rush["pass_rush_snaps"] >= self.min_pass_rush_snaps]
        rush[TARGET] = rush["pressures"] / rush["pass_rush_snaps"]

        combine = pd.read_csv(
            self.data_dir / "combine_results.csv",
            usecols=["nfl_id", *COMBINE_FEATURES],
            na_values=["NA"],
        ).set_index("nfl_id")

        self.data = combine.join(rush, how="inner").sort_index()
        if len(self.data) < 2 * self.n_splits:
            raise ValueError(
                f"Only {len(self.data)} players qualify; lower min_pass_rush_snaps or n_splits."
            )
        return self.data

    def use_data(self, data: pd.DataFrame) -> None:
        """Reuse a frame from another instance's load_data(), to skip re-reading the CSVs."""
        self.data = data

    def _xy(self) -> tuple[pd.DataFrame, pd.Series]:
        if self.data is None:
            self.load_data()
        # All float, so a logged model's signature accepts NaN for any skipped drill.
        return self.data[COMBINE_FEATURES].astype("float64"), self.data[TARGET]

    # ---- model ----------------------------------------------------------------------------

    def _kfold(self, seed_offset: int = 0) -> KFold:
        return KFold(
            n_splits=self.n_splits, shuffle=True, random_state=self.random_state + seed_offset
        )

    def _grid_search(self) -> GridSearchCV:
        return GridSearchCV(
            self.spec.build(self.random_state),
            self.param_grid,
            scoring=SCORING,
            refit="rmse",
            cv=self._kfold(),
            n_jobs=self.n_jobs,
        )

    def train(self) -> GridSearchCV:
        """Grid-search the model over K-fold CV, then refit the best one on all players."""
        X, y = self._xy()
        self.search = self._grid_search().fit(X, y)
        self._permutation = None
        return self.search

    def evaluate(self) -> CVScores:
        """Nested CV: an outer K-fold around the full grid search, for an unbiased score."""
        X, y = self._xy()
        outer = self._kfold(seed_offset=1)
        result = cross_validate(self._grid_search(), X, y, scoring=SCORING, cv=outer)

        folds = {
            "rmse": list(-result["test_rmse"]),
            "mae": list(-result["test_mae"]),
            "r2": list(result["test_r2"]),
            "baseline_rmse": [
                float(np.sqrt(np.mean((y.iloc[test] - y.iloc[train].mean()) ** 2)))
                for train, test in outer.split(X)
            ],
        }

        def summary(metric: str) -> tuple[float, float]:
            return float(np.mean(folds[metric])), float(np.std(folds[metric]))

        return CVScores(
            rmse=summary("rmse"),
            mae=summary("mae"),
            r2=summary("r2"),
            baseline_rmse=summary("baseline_rmse")[0],
            folds={name: [float(v) for v in values] for name, values in folds.items()},
        )

    # ---- results --------------------------------------------------------------------------

    def _require_trained(self) -> GridSearchCV:
        if self.search is None:
            raise RuntimeError("Call train() first.")
        return self.search

    @property
    def best_params(self) -> dict:
        return self._require_trained().best_params_

    @property
    def best_cv_rmse(self) -> float:
        """Inner-CV RMSE of the chosen parameters (optimistic; see evaluate())."""
        return -self._require_trained().best_score_

    def _importance_kind(self, kind: str) -> str:
        if kind not in IMPORTANCE_KINDS:
            raise ValueError(f"Unknown importance kind {kind!r}; choose from {IMPORTANCE_KINDS}")
        if kind == "auto":
            return "native" if self.spec.native_importances else "permutation"
        if kind == "native" and not self.spec.native_importances:
            raise ValueError(f"{self.spec.label} has no native importances; use permutation.")
        return kind

    def feature_importances(self, kind: str = "auto") -> pd.Series:
        """Importance per feature, largest first.

        "native" is the model's own measure (impurity for the forest, including its
        drill-skipped indicators; gain for XGBoost), as shares summing to 1. "permutation" is
        the increase in RMSE when one combine column is shuffled, averaged over repeats, on the
        training players. "auto" uses native where the model has it (SVR does not).
        """
        best = self._require_trained().best_estimator_
        if self._importance_kind(kind) == "native":
            importances = self.spec.native_importances(best, COMBINE_FEATURES)
        else:
            if self._permutation is None:
                X, y = self._xy()
                result = permutation_importance(
                    best,
                    X,
                    y,
                    scoring="neg_root_mean_squared_error",
                    n_repeats=PERMUTATION_REPEATS,
                    random_state=self.random_state,
                    n_jobs=self.n_jobs,
                )
                self._permutation = pd.Series(result.importances_mean, index=COMBINE_FEATURES)
            importances = self._permutation
        return importances.sort_values(ascending=False)

    def importance_description(self, kind: str = "auto") -> str:
        if self._importance_kind(kind) == "native":
            return self.spec.native_importance_label
        return f"permutation: increase in RMSE when shuffled, mean of {PERMUTATION_REPEATS}"

    def plot_feature_importances(
        self, path: Path | None = None, top_n: int | None = None, kind: str = "auto"
    ) -> Path:
        """Save a bar chart of feature_importances() as a PNG; `top_n` keeps only the largest."""
        native = self._importance_kind(kind) == "native"
        return plot_feature_importances(
            self.feature_importances(kind),
            path or ARTIFACTS_DIR / f"dl_pressure_rate_{self.model_type}_feature_importances.png",
            title=f"Feature importance: DL pressure-rate model ({self.spec.label})",
            subtitle=(
                f"{self.spec.label} · "
                + (
                    self.spec.native_importance_label
                    if native
                    else f"permutation importance, {PERMUTATION_REPEATS} repeats"
                )
                + f" · {len(self.data)} DE/DT/NT with ≥{self.min_pass_rush_snaps} pass-rush snaps"
            ),
            labels=FEATURE_LABELS,
            top_n=top_n,
            as_share=native,
            xlabel=None if native else "Increase in RMSE when the feature is shuffled",
        )

    def predict(self, combine: pd.DataFrame) -> np.ndarray:
        """Pressure rates for rows with the COMBINE_FEATURES columns (NaN for skipped drills)."""
        return self._require_trained().predict(combine[COMBINE_FEATURES].astype("float64"))

    def save(self, path: Path | None = None) -> Path:
        """Save the refit best model, which predicts from a combine-features DataFrame."""
        path = Path(path or ARTIFACTS_DIR / f"dl_pressure_rate_{self.model_type}.joblib")
        path.parent.mkdir(parents=True, exist_ok=True)
        joblib.dump(self._require_trained().best_estimator_, path)
        return path

    def log_to_mlflow(
        self,
        scores: CVScores | None = None,
        tracking_uri: str = DEFAULT_TRACKING_URI,
        experiment_name: str = EXPERIMENT_NAME,
        register: bool = True,
        run_name: str | None = None,
        importance_kind: str = "auto",
        plot_importances: bool = False,
        plot_top_n: int | None = None,
    ) -> str:
        """Log the trained model and its results as one MLflow run; returns the run id.

        Pass the result of evaluate() as `scores` to log the nested-CV metrics too. With
        `register`, the model becomes a new version of registered_model_name(model_type).
        With `plot_importances`, the feature-importance chart is logged under results/ too.
        """
        search = self._require_trained()
        X, _ = self._xy()
        # "forest__max_depth" and "regressor__svr__C" log as best_max_depth and best_C.
        best = {f"best_{k.rsplit('__', 1)[-1]}": v for k, v in self.best_params.items()}

        mlflow.set_tracking_uri(tracking_uri)
        mlflow.set_experiment(experiment_name)
        with (
            mlflow.start_run(run_name=run_name or self.model_type) as run,
            tempfile.TemporaryDirectory() as tmp,
        ):
            mlflow.set_tags(
                {
                    "model_type": self.model_type,
                    "estimator": type(search.best_estimator_).__name__,
                    "target": TARGET,
                    "positions": ",".join(DL_POSITIONS),
                }
            )
            mlflow.log_params(
                {
                    "model_type": self.model_type,
                    "min_pass_rush_snaps": self.min_pass_rush_snaps,
                    "n_splits": self.n_splits,
                    "random_state": self.random_state,
                    "n_players": len(X),
                    "features": ",".join(COMBINE_FEATURES),
                    "param_grid": json.dumps(self.param_grid),
                    "importance": self.importance_description(importance_kind),
                    **best,
                }
            )

            mlflow.log_metric("inner_cv_best_rmse", self.best_cv_rmse)
            if scores is not None:
                mlflow.log_metrics(scores.metrics())
                # One step per outer fold, so the UI can chart fold-to-fold spread.
                for name, values in scores.folds.items():
                    for step, value in enumerate(values):
                        mlflow.log_metric(f"outer_fold_{name}", value, step=step)

            dataset = mlflow.data.from_pandas(
                self.data.reset_index(), targets=TARGET, name="dl_combine_pressure_rate"
            )
            mlflow.log_input(dataset, context="training")

            tmp = Path(tmp)
            self.data.to_csv(tmp / "training_data.csv")
            self.feature_importances(importance_kind).rename("importance").to_csv(
                tmp / "feature_importances.csv", index_label="feature"
            )
            pd.DataFrame(search.cv_results_).drop(columns="params").sort_values(
                "rank_test_rmse"
            ).to_csv(tmp / "grid_search_results.csv", index=False)
            for name in ("training_data", "feature_importances", "grid_search_results"):
                mlflow.log_artifact(tmp / f"{name}.csv", artifact_path="results")
            if plot_importances:
                plot = self.plot_feature_importances(
                    tmp / "feature_importances.png", plot_top_n, importance_kind
                )
                mlflow.log_artifact(plot, artifact_path="results")

            model_args = {
                "name": "model",
                "signature": infer_signature(X, search.predict(X)),
                "input_example": X.head(5),
                "registered_model_name": (
                    registered_model_name(self.model_type) if register else None
                ),
            }
            if self.spec.mlflow_flavor == "xgboost":
                mlflow.xgboost.log_model(search.best_estimator_, **model_args)
            else:
                mlflow.sklearn.log_model(
                    search.best_estimator_,
                    # MLflow serializes with skops, which refuses types it can't verify. This
                    # model is built here, so trust the types its spec lists.
                    skops_trusted_types=list(self.spec.skops_trusted_types),
                    **model_args,
                )
            return run.info.run_id


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument(
        "--model",
        nargs="+",
        choices=[*ESTIMATORS, "all"],
        default=["random_forest"],
        help="model type(s) to train, each as its own run (default: random_forest)",
    )
    parser.add_argument("--data-dir", type=Path, default=DEFAULT_DATA_DIR)
    parser.add_argument(
        "--min-snaps",
        type=int,
        default=100,
        help="minimum pass-rush snaps for a player to be included (default: 100)",
    )
    parser.add_argument("--folds", type=int, default=5, help="K for K-fold CV (default: 5)")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=ARTIFACTS_DIR,
        help=f"where to save models and charts (default: {ARTIFACTS_DIR.relative_to(REPO_ROOT)})",
    )
    parser.add_argument(
        "--skip-eval", action="store_true", help="skip the nested-CV evaluation (faster)"
    )
    parser.add_argument(
        "--importance",
        choices=IMPORTANCE_KINDS,
        default="auto",
        help=(
            "feature importance to report: the model's native one, permutation, or auto "
            "(native where available; SVR has none) (default: auto)"
        ),
    )
    parser.add_argument(
        "--plot-importances",
        action="store_true",
        help="save a feature-importance bar chart per model as a PNG, and log it to MLflow",
    )
    parser.add_argument(
        "--plot-top",
        type=int,
        metavar="N",
        help="with --plot-importances, chart only the N most important features",
    )
    parser.add_argument(
        "--tracking-uri",
        default=DEFAULT_TRACKING_URI,
        help="MLflow tracking server (default: $MLFLOW_TRACKING_URI or http://localhost:5000)",
    )
    parser.add_argument(
        "--run-name", help="MLflow run name, suffixed with the model type (default: model type)"
    )
    parser.add_argument(
        "--no-register",
        action="store_true",
        help="log models to their runs without registering new versions",
    )
    parser.add_argument("--no-mlflow", action="store_true", help="don't log to MLflow")
    args = parser.parse_args()

    model_types = list(ESTIMATORS) if "all" in args.model else list(dict.fromkeys(args.model))
    if args.importance == "native":
        lacking = [ESTIMATORS[t].label for t in model_types if not ESTIMATORS[t].native_importances]
        if lacking:
            parser.error(
                f"{', '.join(lacking)} has no native importance; "
                "use --importance permutation or auto"
            )
    data = None
    results: dict[str, CVScores | None] = {}

    for model_type in model_types:
        model = DLinePressureRatePrediction(
            model_type=model_type,
            data_dir=args.data_dir,
            min_pass_rush_snaps=args.min_snaps,
            n_splits=args.folds,
            random_state=args.seed,
        )
        if data is None:
            data = model.load_data()
            print(
                f"{len(data)} DL with ≥{args.min_snaps} pass-rush snaps; "
                f"pressure rate mean {data[TARGET].mean():.3f}, sd {data[TARGET].std():.3f}"
            )
        else:
            model.use_data(data)

        print(f"\n===== {model.spec.label} =====")
        scores = None
        if not args.skip_eval:
            print(f"Nested {args.folds}-fold CV (outer folds unseen by the grid search):")
            scores = model.evaluate()
            print(scores)
        results[model_type] = scores

        model.train()
        print(f"\nBest parameters: {model.best_params}")
        print(f"Inner-CV RMSE of best parameters: {model.best_cv_rmse:.4f}")
        print(f"\nFeature importances ({model.importance_description(args.importance)}):")
        print(model.feature_importances(args.importance).round(4).to_string())
        saved = model.save(args.output_dir / f"dl_pressure_rate_{model_type}.joblib")
        print(f"\nSaved model to {saved}")
        if args.plot_importances:
            plot = model.plot_feature_importances(
                args.output_dir / f"dl_pressure_rate_{model_type}_feature_importances.png",
                args.plot_top,
                args.importance,
            )
            print(f"Saved feature-importance chart to {plot}")

        if not args.no_mlflow:
            run_name = None
            if args.run_name:
                run_name = f"{args.run_name}-{model_type}"
            run_id = model.log_to_mlflow(
                scores,
                tracking_uri=args.tracking_uri,
                register=not args.no_register,
                run_name=run_name,
                importance_kind=args.importance,
                plot_importances=args.plot_importances,
                plot_top_n=args.plot_top,
            )
            print(f"Logged MLflow run {run_id} to {args.tracking_uri}")
            if not args.no_register:
                print(f"Registered as a new version of {registered_model_name(model_type)}")

    scored = {name: s for name, s in results.items() if s is not None}
    if len(scored) > 1:
        print("\n===== Nested-CV comparison =====")
        table = pd.DataFrame(
            {
                ESTIMATORS[name].label: {
                    "RMSE": s.rmse[0],
                    "RMSE sd": s.rmse[1],
                    "MAE": s.mae[0],
                    "R²": s.r2[0],
                    "R² sd": s.r2[1],
                }
                for name, s in scored.items()
            }
        ).T.sort_values("RMSE")
        print(table.round(4).to_string())
        print(f"(predict-the-mean baseline RMSE {next(iter(scored.values())).baseline_rmse:.4f})")


if __name__ == "__main__":
    main()
