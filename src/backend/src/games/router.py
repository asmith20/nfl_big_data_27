from fastapi import APIRouter, HTTPException

from src.database import DbSession
from src.games import service
from src.games.schemas import GameRead, PlayerPlayRead
from src.schemas import Page
from src.utils import PageDep

router = APIRouter(tags=["games"])


@router.get("/games", response_model=Page[GameRead])
def list_games(
    db: DbSession,
    page: PageDep,
    season: int | None = None,
    season_type: str | None = None,
    week: int | None = None,
    team: str | None = None,
):
    """List games, optionally filtered. `team` matches either the home or visiting team."""
    return service.list_games(
        db, page, season=season, season_type=season_type, week=week, team=team
    )


@router.get("/games/{game_id}", response_model=GameRead)
def get_game(game_id: int, db: DbSession):
    game = service.get_game(db, game_id)
    if game is None:
        raise HTTPException(status_code=404, detail="Game not found")
    return game


@router.get("/player-plays", response_model=Page[PlayerPlayRead])
def list_player_plays(
    db: DbSession,
    page: PageDep,
    game_id: int | None = None,
    play_id: int | None = None,
    nfl_id: int | None = None,
    team_abbr: str | None = None,
):
    """Per-player, per-play stats, ordered by game, play and player."""
    return service.list_player_plays(
        db, page, game_id=game_id, play_id=play_id, nfl_id=nfl_id, team_abbr=team_abbr
    )
