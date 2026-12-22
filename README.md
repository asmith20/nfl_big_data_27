# NFL Big Data 2027

Visualizing trends in NFL combine data.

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
| `GET /health` | |

Most list endpoints return `{items, total, limit, offset}` (`limit` up to 1000). The two tracking endpoints return `{items, limit, offset, has_more}` instead (`limit` up to 10,000), since counting tens of millions of rows on each request would be slow.

## Frontend

React 19 + TypeScript, built with Vite, using React Router and TanStack Query. Lives in `src/frontend/`.

Pages (in the sidebar):

- **Player Lookup** (`/players`, `/players/:nflId`): search players by name, position and draft year, and view their measurables, combine drills, NGS scores and career outcomes.
- **Position Stats** (`/positions`): placeholder for per-position tables and charts.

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
