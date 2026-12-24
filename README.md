# NFL Big Data 2027

Visualizing trends in NFL combine data. Kaggle competition info here: https://www.kaggle.com/competitions/nfl-big-data-bowl-2027 

## Docker

The whole stack (PostgreSQL, backend, frontend, MLflow) can run with Docker Compose from the repo root, using `docker-compose.yml` and the `Dockerfile` in each of `src/backend/` and `src/frontend/`. The frontend container serves the production build with nginx and proxies `/api/*` to the backend, the same way the Vite dev server does.

Migrations run automatically on startup (the one-shot `migrate` service). The database lives in the `pgdata` volume, separate from any local PostgreSQL. Its credentials default to `postgres`/`postgres` and the database name to `nfl_big_data`. To change them, set `POSTGRES_USER`, `POSTGRES_PASSWORD` or `POSTGRES_DB` in a root `.env`. Host ports default to 8080 (frontend), 8000 (backend) and 5000 (MLflow); change them with `FRONTEND_PORT`, `BACKEND_PORT` and `MLFLOW_PORT`.

The `mlflow` service is a local tracking server and model registry for the models in `models/` (see [Models](#models)). Its runs, registered models and artifacts persist in the `mlflow` volume, in a SQLite database and a served artifact store. Its image tag is pinned to the `mlflow` version in `models/uv.lock`; bump both together.

### Commands

Run from the repo root (requires Docker and [just](https://github.com/casey/just)):

| Command | Description |
|---|---|
| `just` | List available recipes |
| `just up` | Build the images and start the stack in the background (app at http://localhost:8080, API at http://localhost:8000) |
| `just mlflow` | Start only the MLflow tracking server in the background (UI at http://localhost:5000) |
| `just down` | Stop the stack (`just down -v` also deletes the database and MLflow volumes) |
| `just logs` | Follow logs (or `just logs backend` for one service) |
| `just load-data` | Truncate and reload the Compose database from the CSVs in `src/backend/data/` (~4 min) |

First-time setup: `just up && just load-data`.

## Backend

FastAPI + SQLAlchemy + Alembic on Python 3.14, backed by PostgreSQL. Lives in `src/backend/`.

### Setup

1. Install [uv](https://docs.astral.sh/uv/) and [just](https://github.com/casey/just) (`uv tool install rust-just`).
2. Create `src/backend/src/.env` with your database settings:
   ```
   DATABASE_NAME=nfl_big_data
   DATABASE_HOST=localhost
   DATABASE_PORT=5432
   DATABASE_USER=postgres
   DATABASE_PASSWORD=...
   ```
3. Put the source CSVs in `src/backend/data/`.

### Commands

Run from `src/backend/`:

| Command | Description |
|---|---|
| `just` | List available recipes |
| `just dev` | Run the API with auto-reload at http://127.0.0.1:8000 (interactive docs at `/docs`) |
| `just test` | Run the pytest suite (extra args go to pytest, e.g. `just test -k players -x`) |
| `just lint` | Check linting and formatting with Ruff, without changing files |
| `just format` | Auto-fix lint issues and format the code with Ruff |
| `just migrate` | Apply migrations up to latest (or `just migrate <revision>`) |
| `just migration "message"` | Autogenerate a new migration from model changes |
| `just downgrade` | Roll back one migration (or `just downgrade <revision>`) |
| `just load-data` | Truncate and reload all tables from the CSVs in `data/` (~4 min) |

First-time setup: `just migrate && just load-data`, then `just dev`.

### API

Read-only endpoints, one per table. List endpoints accept `limit` and `offset` plus the filters shown; see `/docs` for full details.

| Endpoint | Filters |
|---|---|
| `GET /players`, `GET /players/{nfl_id}` (includes combine results and career outcomes) | `draft_year`, `nfl_position`, `college_conference`, `name` (partial match) |
| `GET /career-successes`, `GET /career-successes/{nfl_id}` | |
| `GET /combine-results`, `GET /combine-results/{nfl_id}` | `draft_year`, `combine_position` |
| `GET /combine-tracking` | `nfl_id`, `draft_year`, `drill_type`, `drill_name`, `attempt`, `event_id`, `entity_type` |
| `GET /games`, `GET /games/{game_id}` | `season`, `season_type`, `week`, `team` (home or visitor) |
| `GET /player-plays` | `game_id`, `play_id`, `nfl_id`, `team_abbr` |
| `GET /game-tracking` | `game_id`, `play_id`, `nfl_id`, `event` |
| `GET /leaderboards` (positions with a leaderboard and their metric group) | |
| `GET /leaderboards/{position}` | `season`, `season_type` |
| `GET /health` | |

Most list endpoints return `{items, total, limit, offset}` (`limit` up to 1000). The two tracking endpoints return `{items, limit, offset, has_more}` instead (`limit` up to 10,000), since counting tens of millions of rows on each request would be slow.

`GET /leaderboards/{position}` returns `{group, position, rows}` with one row of per-player totals from `player_play` (excluding plays nullified by penalty), unpaginated. The metrics depend on `group`: `receiving` (RB, FB, WR, TE) for routes, targets, receiving, YAC, separation and rushing; `pass_protection` (T, G, C) for pressures and sacks allowed; `defense` (DL, LB, DB) for pass rush, tackling and coverage. Other positions return 404.

## Models

scikit-learn and XGBoost models trained on the CSVs in `src/backend/data/`. Lives in `models/`, a separate uv project so the API doesn't depend on them. See [models/README.md](models/README.md) for how the target is calculated and which combine features are used.

- **DL pressure rate** (`dline_pressure_rate.py`, class `DLinePressureRatePrediction`): predicts a defensive lineman's (DE, DT, NT) pass-rush pressure rate from combine measurables alone. The pressure rate is defined the same way as on the defense leaderboard. Only players with at least 100 pass-rush snaps are included (`--min-snaps`).

  Three model types are defined in `estimators.py`; choose them with `--model` (`random_forest`, `xgboost`, `svr` or `all`):
  - **Random forest:** median imputation with "drill skipped" indicators.
  - **XGBoost:** handles skipped drills natively.
  - **SVR:** imputation and standardized inputs and target.

  For each type, hyperparameters come from a grid search over K-fold CV, and the reported scores come from nested CV. Training several types also prints a comparison table. Each best model is refit on all players and saved to `models/artifacts/dl_pressure_rate_<model>.joblib` (git-ignored).

  Feature importance is the model's own measure by default: impurity for the random forest, gain for XGBoost. SVR has none, so it uses permutation importance, the increase in RMSE when a column is shuffled. `--importance permutation` uses permutation importance for every type, so the three can be compared directly.

Each model type is logged as its own MLflow run (named after the type unless `--run-name` is given) in the `dl-pressure-rate` experiment, with:

- **Parameters:** the model type, the data and CV settings, the search grid, the importance measure and the best hyperparameters (prefix stripped, e.g. `best_max_depth`, `best_C`).
- **Metrics:** the nested-CV RMSE, MAE and R² (mean and std), the predict-the-mean baseline RMSE and the inner-CV RMSE. Per-fold values are logged as `outer_fold_*` steps.
- **Artifacts under `results/`:** the training data, the feature importances and the full grid-search table. With `--plot-importances`, also `feature_importances.png`.
- **Model:** the refit model, with its signature. XGBoost is saved in its native format and the others with skops. It's registered as a new version of `dl-pressure-rate-random-forest`, `dl-pressure-rate-xgboost` or `dl-pressure-rate-svr`. Load one with, e.g., `mlflow.pyfunc.load_model("models:/dl-pressure-rate-xgboost/latest")`; it takes the 12 combine columns, with NaN for skipped drills.

### Setup

Install [uv](https://docs.astral.sh/uv/) and [just](https://github.com/casey/just), put the source CSVs in `src/backend/data/`, then run `just install` from `models/`. Start the tracking server with `just mlflow` from the repo root before training, or train with `--no-mlflow`. To log to another server, set `MLFLOW_TRACKING_URI` or pass `--tracking-uri`.

### Commands

Run from `models/`:

| Command | Description |
|---|---|
| `just` | List available recipes |
| `just install` | Install the model dependencies into `models/.venv` |
| `just train-dl-pressure` | Evaluate with nested CV, grid-search and train a DL pressure-rate model (random forest by default), save it, and log the run to MLflow (~1–2 min). Options: `--model TYPE [TYPE ...]`, `--min-snaps N`, `--folds K`, `--seed N`, `--output-dir DIR`, `--skip-eval`, `--importance {auto,native,permutation}`, `--run-name NAME`, `--tracking-uri URI`, `--no-register`, `--no-mlflow`, `--plot-importances`, `--plot-top N` |
| `just train-dl-pressure-all` | The same for all three model types (random forest, XGBoost, SVR), then print a nested-CV comparison (~2 min). Takes the same options |
| `just train-dl-pressure --plot-importances` | Also save a feature-importance bar chart per model to `models/artifacts/dl_pressure_rate_<model>_feature_importances.png` and log it to MLflow. `--plot-top N` charts only the N most important features |
| `just lint` | Check linting and formatting with Ruff, without changing files |
| `just format` | Auto-fix lint issues and format the code with Ruff |

## Frontend

React 19 + TypeScript, built with Vite, using React Router and TanStack Query. Lives in `src/frontend/`.

Pages (in the sidebar):

- **Player Lookup** (`/players`, `/players/:nflId`): search players by name, position and draft year, and view their measurables, combine drills, NGS scores and career outcomes.
- **Positional Leaderboard** (`/leaderboard`): pick a position (plus optional season, game type and minimum volume) to get a sortable table of its players. Defensive positions show pass-rush, tackling and coverage metrics; offensive linemen show pass-protection metrics; receivers and backs show receiving and rushing metrics.

Below the pages, the sidebar links to the MLflow UI in a new tab. The link uses the host the app was loaded from, on port 5000. Set `VITE_MLFLOW_PORT` to change the port; it's read at build time. Under Docker Compose it's set from `MLFLOW_PORT` automatically.

In development, the Vite server proxies `/api/*` to the backend at `http://127.0.0.1:8000` (override with the `API_URL` environment variable), so run the backend's `just dev` alongside it.

### Setup

1. Install Node.js (LTS), e.g. with [nvm](https://github.com/nvm-sh/nvm): `nvm install --lts`. On a minimal Ubuntu/WSL install Node also needs `sudo apt install libatomic1`.
2. From `src/frontend/`, run `just install`.

### Commands

Run from `src/frontend/`:

| Command | Description |
|---|---|
| `just` | List available recipes |
| `just install` | Install dependencies from `package-lock.json` |
| `just dev` | Run the dev server at http://localhost:5173 |
| `just build` | Type-check and build a production bundle into `dist/` |
| `just preview` | Serve the production build locally |
| `just typecheck` | Type-check without building |
| `just lint` | Lint with ESLint |
