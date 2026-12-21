from sqlalchemy import select
from sqlalchemy.orm import Session

from src.game_tracking.models import GameTracking
from src.utils import PageParams, slice_, where_equal


def list_game_tracking(
    db: Session,
    page: PageParams,
    *,
    game_id: int | None = None,
    play_id: int | None = None,
    nfl_id: int | None = None,
    event: str | None = None,
) -> dict:
    """Frames ordered by game, play, player and time (the primary key)."""
    stmt = where_equal(
        select(GameTracking).order_by(
            GameTracking.game_id, GameTracking.play_id, GameTracking.nfl_id, GameTracking.time
        ),
        {
            GameTracking.game_id: game_id,
            GameTracking.play_id: play_id,
            GameTracking.nfl_id: nfl_id,
            GameTracking.event: event,
        },
    )
    return slice_(db, stmt, page)
