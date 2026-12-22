"""Per-player season totals from player_play, with metrics chosen by position group."""

from sqlalchemy import ColumnElement, Select, distinct, func, select
from sqlalchemy.orm import Session

from src.games.models import Game, PlayerPlay
from src.leaderboards.schemas import (
    DefenseLeaderboard,
    DefenseRow,
    PassProtectionLeaderboard,
    PassProtectionRow,
    PositionGroup,
    ReceivingLeaderboard,
    ReceivingRow,
)
from src.players.models import NFLPosition, Player

P = NFLPosition
POSITION_GROUPS: dict[NFLPosition, PositionGroup] = {
    **dict.fromkeys([P.WR, P.TE, P.RB, P.FB], PositionGroup.RECEIVING),
    **dict.fromkeys([P.T, P.G, P.C], PositionGroup.PASS_PROTECTION),
    **dict.fromkeys(
        [P.DE, P.DT, P.NT, P.OLB, P.ILB, P.MLB, P.LB, P.CB, P.FS, P.SS, P.DB],
        PositionGroup.DEFENSE,
    ),
}

pp = PlayerPlay


def count_if(condition: ColumnElement[bool]) -> ColumnElement[int]:
    return func.count().filter(condition)


def total(column: ColumnElement) -> ColumnElement:
    return func.coalesce(func.sum(column), 0)


def ratio(numerator: float, denominator: float) -> float | None:
    return numerator / denominator if denominator else None


def _aggregate(
    db: Session,
    position: NFLPosition,
    season: int | None,
    season_type: str | None,
    metrics: dict[str, ColumnElement],
) -> list[dict]:
    """One row per player at `position`, with games, snaps and the given aggregates."""
    stmt: Select = (
        select(
            Player.nfl_id,
            Player.display_name,
            Player.draft_year,
            Player.nfl_position,
            func.count(distinct(pp.game_id)).label("games"),
            func.count().label("snaps"),
            *(expr.label(name) for name, expr in metrics.items()),
        )
        .join(pp, pp.nfl_id == Player.nfl_id)
        .where(Player.nfl_position == position, pp.play_nullified_by_penalty.is_(False))
        .group_by(Player.nfl_id, Player.display_name, Player.draft_year, Player.nfl_position)
        .order_by(Player.nfl_id)
    )
    if season is not None or season_type is not None:
        stmt = stmt.join(Game, Game.game_id == pp.game_id)
        if season is not None:
            stmt = stmt.where(Game.season == season)
        if season_type is not None:
            stmt = stmt.where(Game.season_type == season_type)
    return [dict(row._mapping) for row in db.execute(stmt)]


def _defense(db: Session, position, season, season_type) -> DefenseLeaderboard:
    pass_play = pp.pass_result.is_not(None)
    in_coverage = pp.coverage_assignment.is_not(None) & (pp.coverage_assignment != "NO_ASSIGNMENT")
    rows = _aggregate(
        db,
        position,
        season,
        season_type,
        {
            # Get-off is only measured for players who rushed.
            "pass_rush_snaps": count_if(pass_play & pp.player_get_off.is_not(None)),
            # Time to pressure is set exactly on the plays where the player pressured the QB.
            "pressures": count_if(pp.time_to_pressure.is_not(None)),
            "sacks": total(pp.sack),
            "tackles": total(pp.tackle),
            "assists": total(pp.assist),
            "tackles_for_loss": count_if(pp.tackle_for_loss.is_(True)),
            "forced_fumbles": total(pp.caused_forced_fumble),
            "avg_get_off": func.avg(pp.player_get_off),
            "coverage_snaps": count_if(in_coverage),
            "man_snaps": count_if(pp.coverage_assignment == "MAN"),
        },
    )
    return DefenseLeaderboard(
        group=PositionGroup.DEFENSE,
        position=position,
        rows=[
            DefenseRow(
                **r,
                pressure_rate=ratio(r["pressures"], r["pass_rush_snaps"]),
                man_coverage_rate=ratio(r["man_snaps"], r["coverage_snaps"]),
            )
            for r in rows
        ],
    )


def _pass_protection(db: Session, position, season, season_type) -> PassProtectionLeaderboard:
    rows = _aggregate(
        db,
        position,
        season,
        season_type,
        {
            "pass_block_snaps": count_if(pp.pressure_allowed.is_not(None)),
            "pressures_allowed": count_if(pp.pressure_allowed.is_(True)),
            "sacks_allowed": total(pp.sack_allowed),
            "avg_peak_pressure_probability": func.avg(pp.peak_pressure_probability_allowed),
            "avg_time_to_pressure": func.avg(pp.time_to_pressure_allowed),
            "avg_rushers_encountered": func.avg(pp.pass_rushers_encountered),
        },
    )
    return PassProtectionLeaderboard(
        group=PositionGroup.PASS_PROTECTION,
        position=position,
        rows=[
            PassProtectionRow(
                **r,
                pressure_rate_allowed=ratio(r["pressures_allowed"], r["pass_block_snaps"]),
            )
            for r in rows
        ],
    )


def _receiving(db: Session, position, season, season_type) -> ReceivingLeaderboard:
    rows = _aggregate(
        db,
        position,
        season,
        season_type,
        {
            "routes": count_if(pp.route_ran.is_not(None)),
            "targets": count_if(pp.target.is_(True)),
            "receptions": count_if(pp.target.is_(True) & (pp.pass_result == "C")),
            "receiving_yards": total(pp.rec_yards),
            "yards_after_catch": total(pp.yards_after_catch),
            # SUM skips rows where either side is NULL.
            "yac_over_expected": func.sum(pp.yards_after_catch - pp.expected_yards_after_catch),
            "avg_separation": func.avg(pp.separation_at_pass_forward),
            "rushes": count_if(pp.rush_yards.is_not(None)),
            "rushing_yards": total(pp.rush_yards),
            "fumbles": total(pp.fumble),
        },
    )
    return ReceivingLeaderboard(
        group=PositionGroup.RECEIVING,
        position=position,
        rows=[
            ReceivingRow(
                **r,
                catch_rate=ratio(r["receptions"], r["targets"]),
                yards_per_route=ratio(r["receiving_yards"], r["routes"]),
            )
            for r in rows
        ],
    )


_BUILDERS = {
    PositionGroup.DEFENSE: _defense,
    PositionGroup.PASS_PROTECTION: _pass_protection,
    PositionGroup.RECEIVING: _receiving,
}


def get_leaderboard(
    db: Session,
    position: NFLPosition,
    *,
    season: int | None = None,
    season_type: str | None = None,
):
    """The leaderboard for `position`, which must be a key of POSITION_GROUPS."""
    return _BUILDERS[POSITION_GROUPS[position]](db, position, season, season_type)
