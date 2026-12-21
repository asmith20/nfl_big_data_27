"""Load the CSVs in src/backend/data into the database.

Run from src/backend after `alembic upgrade head`:

    uv run python -m scripts.load_data [--data-dir PATH]

Every table is truncated and reloaded inside a single transaction, so a failed
run leaves the database unchanged. Files are streamed to PostgreSQL with COPY,
which parses the CSV server-side (including quoted newlines in play descriptions).
"""

import argparse
import csv
import time
from pathlib import Path

from sqlalchemy import String, Table

import src.combine.models  # noqa: F401  (register all tables on Base.metadata)
import src.game_tracking.models  # noqa: F401
import src.games.models  # noqa: F401
import src.players.models  # noqa: F401
from src.database import Base, engine

DEFAULT_DATA_DIR = Path(__file__).resolve().parents[1] / "data"
CHUNK_SIZE = 1 << 20  # 1 MiB

# Source CSV header -> database column name, where they differ.
COLUMN_RENAMES = {
    "player_play": {"visitor_team_win_probility_added": "visitor_team_win_probability_added"},
}

# (table, file glob) in foreign-key order: parents before children.
LOAD_ORDER = [
    ("players", "players.csv"),
    ("player_career_successes", "player_career_successes.csv"),
    ("combine_results", "combine_results.csv"),
    ("combine_tracking", "combine_tracking.csv"),
    ("games", "games.csv"),
    ("player_play", "player_play.csv"),
    ("game_tracking", "game_tracking_*.csv"),
]


def csv_columns(path: Path, table: Table) -> list[str]:
    """Map the CSV header to table columns, failing loudly on any mismatch."""
    with path.open(newline="", encoding="utf-8") as f:
        header = next(csv.reader(f))
    renames = COLUMN_RENAMES.get(table.name, {})
    columns = [renames.get(name, name) for name in header]

    expected = set(table.columns.keys())
    missing, unexpected = expected - set(columns), set(columns) - expected
    if missing or unexpected:
        raise ValueError(
            f"{path.name} does not match table {table.name}: "
            f"missing={sorted(missing)} unexpected={sorted(unexpected)}"
        )
    return columns


def copy_file(cur, path: Path, table: Table) -> int:
    columns = ", ".join(f'"{c}"' for c in csv_columns(path, table))
    sql = f"COPY {table.name} ({columns}) FROM STDIN WITH (FORMAT csv, HEADER true, NULL 'NA')"
    with path.open("rb") as f, cur.copy(sql) as copy:
        while chunk := f.read(CHUNK_SIZE):
            copy.write(chunk)
    return cur.rowcount


def blank_strings_to_null(cur, table: Table) -> None:
    """Quoted empty fields ("") load as '' rather than NULL; normalise them."""
    for col in table.columns:
        if col.nullable and isinstance(col.type, String):
            cur.execute(f'UPDATE {table.name} SET "{col.name}" = NULL WHERE "{col.name}" = \'\'')
            if cur.rowcount:
                print(f"    {table.name}.{col.name}: {cur.rowcount:,} empty strings -> NULL")


def load(data_dir: Path) -> None:
    tables = Base.metadata.tables
    plan = []
    for table_name, pattern in LOAD_ORDER:
        files = sorted(data_dir.glob(pattern))
        if not files:
            raise FileNotFoundError(f"No files matching {pattern} in {data_dir}")
        plan.append((tables[table_name], files))

    start = time.perf_counter()
    with engine.begin() as conn:
        raw = conn.connection.driver_connection  # psycopg connection, for COPY
        with raw.cursor() as cur:
            names = ", ".join(table.name for table, _ in plan)
            print(f"Truncating {names}")
            cur.execute(f"TRUNCATE {names}")

            for table, files in plan:
                for path in files:
                    t0 = time.perf_counter()
                    rows = copy_file(cur, path, table)
                    elapsed = time.perf_counter() - t0
                    print(f"  {path.name} -> {table.name}: {rows:,} rows in {elapsed:.1f}s")
                blank_strings_to_null(cur, table)

        print("Committing")
    # ANALYZE outside the load transaction so the planner sees fresh statistics.
    with engine.connect().execution_options(isolation_level="AUTOCOMMIT") as conn:
        for table, _ in plan:
            conn.exec_driver_sql(f"ANALYZE {table.name}")
    print(f"Done in {time.perf_counter() - start:.1f}s")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--data-dir", type=Path, default=DEFAULT_DATA_DIR)
    args = parser.parse_args()
    load(args.data_dir)


if __name__ == "__main__":
    main()
