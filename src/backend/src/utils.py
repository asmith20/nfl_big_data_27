from dataclasses import dataclass
from typing import Annotated, Any

from fastapi import Depends, Query
from sqlalchemy import Select, func, select
from sqlalchemy.orm import InstrumentedAttribute, Session


@dataclass(frozen=True)
class PageParams:
    limit: int
    offset: int


def page_params(
    limit: Annotated[int, Query(ge=1, le=1000)] = 100,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> PageParams:
    return PageParams(limit, offset)


def tracking_page_params(
    limit: Annotated[int, Query(ge=1, le=10_000)] = 1000,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> PageParams:
    return PageParams(limit, offset)


PageDep = Annotated[PageParams, Depends(page_params)]
TrackingPageDep = Annotated[PageParams, Depends(tracking_page_params)]


def where_equal(stmt: Select, filters: dict[InstrumentedAttribute, Any]) -> Select:
    """Add `column == value` conditions for every filter that was provided."""
    for column, value in filters.items():
        if value is not None:
            stmt = stmt.where(column == value)
    return stmt


def paginate(db: Session, stmt: Select, page: PageParams) -> dict:
    """Run `stmt` for one page and count all matching rows. `stmt` must be ordered."""
    total = db.scalar(select(func.count()).select_from(stmt.order_by(None).subquery()))
    items = db.scalars(stmt.limit(page.limit).offset(page.offset)).all()
    return {"items": items, "total": total, "limit": page.limit, "offset": page.offset}


def slice_(db: Session, stmt: Select, page: PageParams) -> dict:
    """Like paginate, but skips the count: fetches one extra row to detect more results."""
    rows = db.scalars(stmt.limit(page.limit + 1).offset(page.offset)).all()
    return {
        "items": rows[: page.limit],
        "limit": page.limit,
        "offset": page.offset,
        "has_more": len(rows) > page.limit,
    }
