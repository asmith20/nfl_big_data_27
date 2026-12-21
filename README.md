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
