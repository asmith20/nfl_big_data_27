from fastapi import APIRouter

from src.database import DbSession
from src.game_tracking import service
from src.game_tracking.schemas import GameTrackingRead
from src.schemas import Slice
from src.utils import TrackingPageDep

router = APIRouter(tags=["game tracking"])


@router.get("/game-tracking", response_model=Slice[GameTrackingRead])
def list_game_tracking(
    db: DbSession,
    page: TrackingPageDep,
    game_id: int | None = None,
    play_id: int | None = None,
    nfl_id: int | None = None,
    event: str | None = None,
):
    """Frame-level game tracking, ordered by game, play, player and time."""
    return service.list_game_tracking(
        db, page, game_id=game_id, play_id=play_id, nfl_id=nfl_id, event=event
    )
