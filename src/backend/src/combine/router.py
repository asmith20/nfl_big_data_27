from fastapi import APIRouter, HTTPException

from src.combine import service
from src.combine.schemas import CombineResultRead, CombineTrackingRead
from src.database import DbSession
from src.schemas import Page, Slice
from src.utils import PageDep, TrackingPageDep

router = APIRouter(tags=["combine"])


@router.get("/combine-results", response_model=Page[CombineResultRead])
def list_combine_results(
    db: DbSession,
    page: PageDep,
    draft_year: int | None = None,
    combine_position: str | None = None,
):
    return service.list_combine_results(
        db, page, draft_year=draft_year, combine_position=combine_position
    )


@router.get("/combine-results/{nfl_id}", response_model=CombineResultRead)
def get_combine_result(nfl_id: int, db: DbSession):
    row = service.get_combine_result(db, nfl_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Combine result not found")
    return row


@router.get("/combine-tracking", response_model=Slice[CombineTrackingRead])
def list_combine_tracking(
    db: DbSession,
    page: TrackingPageDep,
    nfl_id: int | None = None,
    draft_year: int | None = None,
    drill_type: str | None = None,
    drill_name: str | None = None,
    attempt: int | None = None,
    event_id: str | None = None,
    entity_type: str | None = None,
):
    """Frame-level combine drill tracking, ordered by player, drill event and time."""
    return service.list_combine_tracking(
        db,
        page,
        nfl_id=nfl_id,
        draft_year=draft_year,
        drill_type=drill_type,
        drill_name=drill_name,
        attempt=attempt,
        event_id=event_id,
        entity_type=entity_type,
    )
