from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from src.games.models import Game, PlayerPlay
from src.utils import PageParams, paginate, where_equal


def list_games(
    db: Session,
    page: PageParams,
    *,
    season: int | None = None,
    season_type: str | None = None,
    week: int | None = None,
    team: str | None = None,
) -> dict:
    """`team` matches either the home or the visiting team."""
    stmt = where_equal(
        select(Game).order_by(Game.game_id),
        {Game.season: season, Game.season_type: season_type, Game.week: week},
    )
    if team:
        stmt = stmt.where(or_(Game.home_team_abbr == team, Game.visitor_team_abbr == team))
    return paginate(db, stmt, page)


def get_game(db: Session, game_id: int) -> Game | None:
    return db.get(Game, game_id)


def list_player_plays(
    db: Session,
    page: PageParams,
    *,
    game_id: int | None = None,
    play_id: int | None = None,
    nfl_id: int | None = None,
    team_abbr: str | None = None,
) -> dict:
    stmt = where_equal(
        select(PlayerPlay).order_by(PlayerPlay.game_id, PlayerPlay.play_id, PlayerPlay.nfl_id),
        {
            PlayerPlay.game_id: game_id,
            PlayerPlay.play_id: play_id,
            PlayerPlay.nfl_id: nfl_id,
            PlayerPlay.team_abbr: team_abbr,
        },
    )
    return paginate(db, stmt, page)
