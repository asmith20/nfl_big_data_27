from fastapi import APIRouter, HTTPException

from src.database import DbSession
from src.players import service
from src.players.models import NFLPosition
from src.players.schemas import PlayerCareerSuccessesRead, PlayerDetail, PlayerRead
from src.schemas import Page
from src.utils import PageDep

router = APIRouter(tags=["players"])


@router.get("/players", response_model=Page[PlayerRead])
def list_players(
    db: DbSession,
    page: PageDep,
    draft_year: int | None = None,
    nfl_position: NFLPosition | None = None,
    college_conference: str | None = None,
    name: str | None = None,
):
    """List players, optionally filtered. `name` matches part of the display name."""
    return service.list_players(
        db,
        page,
        draft_year=draft_year,
        nfl_position=nfl_position,
        college_conference=college_conference,
        name=name,
    )


@router.get("/positions", response_model=list[NFLPosition])
def list_positions():
    """Every NFL position a player can have, in roster order (offense, defense, special teams)."""
    return list(NFLPosition)


@router.get("/players/{nfl_id}", response_model=PlayerDetail)
def get_player(nfl_id: int, db: DbSession):
    """A player with their combine results and career outcomes."""
    player = service.get_player(db, nfl_id)
    if player is None:
        raise HTTPException(status_code=404, detail="Player not found")
    return player


@router.get("/career-successes", response_model=Page[PlayerCareerSuccessesRead])
def list_career_successes(db: DbSession, page: PageDep):
    return service.list_career_successes(db, page)


@router.get("/career-successes/{nfl_id}", response_model=PlayerCareerSuccessesRead)
def get_career_successes(nfl_id: int, db: DbSession):
    row = service.get_career_successes(db, nfl_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Career successes not found")
    return row
