from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from src.players.models import NFLPosition, Player, PlayerCareerSuccesses
from src.utils import PageParams, paginate, where_equal


def list_players(
    db: Session,
    page: PageParams,
    *,
    draft_year: int | None = None,
    nfl_position: NFLPosition | None = None,
    college_conference: str | None = None,
    name: str | None = None,
) -> dict:
    stmt = where_equal(
        select(Player).order_by(Player.nfl_id),
        {
            Player.draft_year: draft_year,
            Player.nfl_position: nfl_position,
            Player.college_conference: college_conference,
        },
    )
    if name:
        stmt = stmt.where(Player.display_name.icontains(name))
    return paginate(db, stmt, page)


def get_player(db: Session, nfl_id: int) -> Player | None:
    """A player with their combine result and career successes eagerly loaded."""
    return db.get(
        Player,
        nfl_id,
        options=[selectinload(Player.combine_result), selectinload(Player.career_successes)],
    )


def list_career_successes(db: Session, page: PageParams) -> dict:
    stmt = select(PlayerCareerSuccesses).order_by(PlayerCareerSuccesses.nfl_id)
    return paginate(db, stmt, page)


def get_career_successes(db: Session, nfl_id: int) -> PlayerCareerSuccesses | None:
    return db.get(PlayerCareerSuccesses, nfl_id)
