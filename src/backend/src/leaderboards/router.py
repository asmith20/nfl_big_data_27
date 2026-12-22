from fastapi import APIRouter, HTTPException

from src.database import DbSession
from src.leaderboards import service
from src.leaderboards.schemas import Leaderboard, LeaderboardPosition
from src.players.models import NFLPosition

router = APIRouter(tags=["leaderboards"])


@router.get("/leaderboards", response_model=list[LeaderboardPosition])
def list_leaderboard_positions():
    """Positions that have a leaderboard, in roster order, with the metric group each shows."""
    return [
        {"position": p, "group": service.POSITION_GROUPS[p]}
        for p in NFLPosition
        if p in service.POSITION_GROUPS
    ]


@router.get("/leaderboards/{position}", response_model=Leaderboard)
def get_leaderboard(
    position: NFLPosition,
    db: DbSession,
    season: int | None = None,
    season_type: str | None = None,
):
    """Per-player totals for one position, excluding plays nullified by penalty.

    Defensive positions get pass-rush, tackling and coverage metrics; offensive linemen
    get pass-protection metrics; receivers and backs get receiving and rushing metrics.
    """
    if position not in service.POSITION_GROUPS:
        raise HTTPException(status_code=404, detail=f"No leaderboard for position {position}")
    return service.get_leaderboard(db, position, season=season, season_type=season_type)
