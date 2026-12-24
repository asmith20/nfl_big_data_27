"""Predict a defensive lineman's NFL pass-rush pressure rate from combine measurables alone.

The target matches the backend's defense leaderboard (src/backend/src/leaderboards/service.py):
pressures / pass-rush snaps over every play in player_play not nullified by penalty, where a
pass-rush snap is a pass play with a measured get-off and a pressure is a play with a
time to pressure.

Each run is logged to MLflow (the `mlflow` service in docker-compose.yml by default): parameters,
nested-CV metrics, the grid-search results, feature importances, the training data and the
refit model, which is also registered in the model registry.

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
import numpy as np
import pandas as pd
from mlflow.models import infer_signature
from sklearn.ensemble import RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.model_selection import GridSearchCV, KFold, cross_validate
from sklearn.pipeline import Pipeline

from plots import plot_feature_importances

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DATA_DIR = REPO_ROOT / "src" / "backend" / "data"
ARTIFACTS_DIR = Path(__file__).resolve().parent / "artifacts"
DEFAULT_MODEL_PATH = ARTIFACTS_DIR / "dl_pressure_rate.joblib"
DEFAULT_IMPORTANCES_PLOT_PATH = ARTIFACTS_DIR / "dl_pressure_rate_feature_importances.png"

DEFAULT_TRACKING_URI = os.environ.get("MLFLOW_TRACKING_URI", "http://localhost:5000")
EXPERIMENT_NAME = "dl-pressure-rate"
REGISTERED_MODEL_NAME = "dl-pressure-rate"
SKOPS_TRUSTED_TYPES = ["numpy.dtype", "sklearn.tree._tree.Tree"]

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

DEFAULT_PARAM_GRID = {
    "forest__n_estimators": [200, 500],
    "forest__max_depth": [None, 3, 5],
    "forest__min_samples_leaf": [1, 3, 5, 10],
    "forest__max_features": [1.0, 0.5, "sqrt"],
}

SCORING = {
    "rmse": "neg_root_mean_squared_error",
    "mae": "neg_mean_absolute_error",
    "r2": "r2",
}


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
    """Random forest predicting DL pressure rate from combine metrics.

    Hyperparameters are chosen with a grid search over K-fold CV. `evaluate` wraps that search
    in an outer K-fold loop (nested CV), so its scores come from players the search never saw.
    """

    def __init__(
        self,
        data_dir: Path = DEFAULT_DATA_DIR,
        min_pass_rush_snaps: int = 100,
        n_splits: int = 5,
        param_grid: dict | None = None,
        random_state: int = 42,
        n_jobs: int = -1,
    ):
        self.data_dir = Path(data_dir)
        self.min_pass_rush_snaps = min_pass_rush_snaps
        self.n_splits = n_splits
        self.param_grid = param_grid or DEFAULT_PARAM_GRID
        self.random_state = random_state
        self.n_jobs = n_jobs

        self.data: pd.DataFrame | None = None
        self.search: GridSearchCV | None = None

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

    def _xy(self) -> tuple[pd.DataFrame, pd.Series]:
        if self.data is None:
            self.load_data()
        # All float, so a logged model's signature accepts NaN for any skipped drill.
        return self.data[COMBINE_FEATURES].astype("float64"), self.data[TARGET]

    # ---- model ----------------------------------------------------------------------------

    def _pipeline(self) -> Pipeline:
        # Many players skip some drills. Imputing inside the pipeline keeps each CV fold's
        # medians out of its validation rows; the indicators let the forest use "skipped".
        return Pipeline(
            [
                ("impute", SimpleImputer(strategy="median", add_indicator=True)),
                ("forest", RandomForestRegressor(random_state=self.random_state)),
            ]
        )

    def _kfold(self, seed_offset: int = 0) -> KFold:
        return KFold(
            n_splits=self.n_splits, shuffle=True, random_state=self.random_state + seed_offset
        )

    def _grid_search(self) -> GridSearchCV:
        return GridSearchCV(
            self._pipeline(),
            self.param_grid,
            scoring=SCORING,
            refit="rmse",
            cv=self._kfold(),
            n_jobs=self.n_jobs,
        )

    def train(self) -> GridSearchCV:
        """Grid-search the forest over K-fold CV, then refit the best one on all players."""
        X, y = self._xy()
        self.search = self._grid_search().fit(X, y)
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

    def feature_importances(self) -> pd.Series:
        """Impurity-based importances, including the drill-skipped indicator columns."""
        best = self._require_trained().best_estimator_
        names = best.named_steps["impute"].get_feature_names_out(COMBINE_FEATURES)
        importances = best.named_steps["forest"].feature_importances_
        return pd.Series(importances, index=names).sort_values(ascending=False)

    def plot_feature_importances(
        self, path: Path = DEFAULT_IMPORTANCES_PLOT_PATH, top_n: int | None = None
    ) -> Path:
        """Save a bar chart of feature_importances() as a PNG; `top_n` keeps only the largest."""
        return plot_feature_importances(
            self.feature_importances(),
            path,
            title="Feature importance: DL pressure-rate model",
            subtitle=(
                f"Random forest feature importance (mean decrease in impurity) · "
                f"{len(self.data)} DE/DT/NT with ≥{self.min_pass_rush_snaps} pass-rush snaps"
            ),
            labels=FEATURE_LABELS,
            top_n=top_n,
        )

    def predict(self, combine: pd.DataFrame) -> np.ndarray:
        """Pressure rates for rows with the COMBINE_FEATURES columns (NaN for skipped drills)."""
        return self._require_trained().predict(combine[COMBINE_FEATURES])

    def save(self, path: Path = DEFAULT_MODEL_PATH) -> Path:
        """Save the refit best pipeline, which predicts from a combine-features DataFrame."""
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        joblib.dump(self._require_trained().best_estimator_, path)
        return path

    def log_to_mlflow(
        self,
        scores: CVScores | None = None,
        tracking_uri: str = DEFAULT_TRACKING_URI,
        experiment_name: str = EXPERIMENT_NAME,
        registered_model_name: str | None = REGISTERED_MODEL_NAME,
        run_name: str | None = None,
        plot_importances: bool = False,
        plot_top_n: int | None = None,
    ) -> str:
        """Log the trained model and its results as one MLflow run; returns the run id.

        Pass the result of evaluate() as `scores` to log the nested-CV metrics too. With a
        `registered_model_name`, the model becomes a new version of that registered model.
        With `plot_importances`, the feature-importance chart is logged under results/ too.
        """
        search = self._require_trained()
        X, _ = self._xy()
        best = {f"best_{k.removeprefix('forest__')}": v for k, v in self.best_params.items()}

        mlflow.set_tracking_uri(tracking_uri)
        mlflow.set_experiment(experiment_name)
        with mlflow.start_run(run_name=run_name) as run, tempfile.TemporaryDirectory() as tmp:
            mlflow.set_tags(
                {
                    "model_type": "RandomForestRegressor",
                    "target": TARGET,
                    "positions": ",".join(DL_POSITIONS),
                }
            )
            mlflow.log_params(
                {
                    "min_pass_rush_snaps": self.min_pass_rush_snaps,
                    "n_splits": self.n_splits,
                    "random_state": self.random_state,
                    "n_players": len(X),
                    "features": ",".join(COMBINE_FEATURES),
                    "param_grid": json.dumps(self.param_grid),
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
            self.feature_importances().rename("importance").to_csv(
                tmp / "feature_importances.csv", index_label="feature"
            )
            pd.DataFrame(search.cv_results_).drop(columns="params").sort_values(
                "rank_test_rmse"
            ).to_csv(tmp / "grid_search_results.csv", index=False)
            for name in ("training_data", "feature_importances", "grid_search_results"):
                mlflow.log_artifact(tmp / f"{name}.csv", artifact_path="results")
            if plot_importances:
                plot = self.plot_feature_importances(tmp / "feature_importances.png", plot_top_n)
                mlflow.log_artifact(plot, artifact_path="results")

            mlflow.sklearn.log_model(
                search.best_estimator_,
                name="model",
                signature=infer_signature(X, search.predict(X)),
                input_example=X.head(5),
                registered_model_name=registered_model_name,
                # MLflow serializes with skops, which refuses types it can't verify. This model
                # is built here, so trust the forest's tree storage and the dtypes it holds.
                skops_trusted_types=SKOPS_TRUSTED_TYPES,
            )
            return run.info.run_id


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--data-dir", type=Path, default=DEFAULT_DATA_DIR)
    parser.add_argument(
        "--min-snaps",
        type=int,
        default=100,
        help="minimum pass-rush snaps for a player to be included (default: 100)",
    )
    parser.add_argument("--folds", type=int, default=5, help="K for K-fold CV (default: 5)")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--output", type=Path, default=DEFAULT_MODEL_PATH)
    parser.add_argument(
        "--skip-eval", action="store_true", help="skip the nested-CV evaluation (faster)"
    )
    parser.add_argument(
        "--tracking-uri",
        default=DEFAULT_TRACKING_URI,
        help="MLflow tracking server (default: $MLFLOW_TRACKING_URI or http://localhost:5000)",
    )
    parser.add_argument("--run-name", help="MLflow run name (default: generated)")
    parser.add_argument(
        "--no-register",
        action="store_true",
        help=f"log the model to the run without registering a new {REGISTERED_MODEL_NAME} version",
    )
    parser.add_argument("--no-mlflow", action="store_true", help="don't log to MLflow")
    parser.add_argument(
        "--plot-importances",
        type=Path,
        nargs="?",
        const=DEFAULT_IMPORTANCES_PLOT_PATH,
        metavar="PATH",
        help=(
            "save a feature-importance bar chart as a PNG, and log it to MLflow "
            f"(default path: {DEFAULT_IMPORTANCES_PLOT_PATH.relative_to(REPO_ROOT)})"
        ),
    )
    parser.add_argument(
        "--plot-top",
        type=int,
        metavar="N",
        help="with --plot-importances, chart only the N most important features",
    )
    args = parser.parse_args()

    model = DLinePressureRatePrediction(
        data_dir=args.data_dir,
        min_pass_rush_snaps=args.min_snaps,
        n_splits=args.folds,
        random_state=args.seed,
    )
    data = model.load_data()
    print(
        f"{len(data)} DL with ≥{args.min_snaps} pass-rush snaps; "
        f"pressure rate mean {data[TARGET].mean():.3f}, sd {data[TARGET].std():.3f}"
    )

    scores = None
    if not args.skip_eval:
        print(f"\nNested {args.folds}-fold CV (outer folds unseen by the grid search):")
        scores = model.evaluate()
        print(scores)

    model.train()
    print(f"\nBest parameters: {model.best_params}")
    print(f"Inner-CV RMSE of best parameters: {model.best_cv_rmse:.4f}")
    print("\nFeature importances:")
    print(model.feature_importances().round(3).to_string())
    print(f"\nSaved model to {model.save(args.output)}")
    if args.plot_importances:
        plot = model.plot_feature_importances(args.plot_importances, args.plot_top)
        print(f"Saved feature-importance chart to {plot}")

    if not args.no_mlflow:
        run_id = model.log_to_mlflow(
            scores,
            tracking_uri=args.tracking_uri,
            registered_model_name=None if args.no_register else REGISTERED_MODEL_NAME,
            run_name=args.run_name,
            plot_importances=args.plot_importances is not None,
            plot_top_n=args.plot_top,
        )
        print(f"Logged MLflow run {run_id} to {args.tracking_uri} (experiment {EXPERIMENT_NAME})")


if __name__ == "__main__":
    main()
