from sqlalchemy import select
from sqlalchemy.orm import Session

from src.combine.models import CombineResult, CombineTracking
from src.utils import PageParams, paginate, slice_, where_equal


def list_combine_results(
    db: Session,
    page: PageParams,
    *,
    draft_year: int | None = None,
    combine_position: str | None = None,
) -> dict:
    stmt = where_equal(
        select(CombineResult).order_by(CombineResult.nfl_id),
        {CombineResult.draft_year: draft_year, CombineResult.combine_position: combine_position},
    )
    return paginate(db, stmt, page)


def get_combine_result(db: Session, nfl_id: int) -> CombineResult | None:
    return db.get(CombineResult, nfl_id)


def list_combine_tracking(
    db: Session,
    page: PageParams,
    *,
    nfl_id: int | None = None,
    draft_year: int | None = None,
    drill_type: str | None = None,
    drill_name: str | None = None,
    attempt: int | None = None,
    event_id: str | None = None,
    entity_type: str | None = None,
) -> dict:
    """Frames ordered by player, drill event, entity and time (the primary key)."""
    stmt = where_equal(
        select(CombineTracking).order_by(
            CombineTracking.nfl_id,
            CombineTracking.event_id,
            CombineTracking.entity_type,
            CombineTracking.time,
        ),
        {
            CombineTracking.nfl_id: nfl_id,
            CombineTracking.draft_year: draft_year,
            CombineTracking.drill_type: drill_type,
            CombineTracking.drill_name: drill_name,
            CombineTracking.attempt: attempt,
            CombineTracking.event_id: event_id,
            CombineTracking.entity_type: entity_type,
        },
    )
    return slice_(db, stmt, page)
