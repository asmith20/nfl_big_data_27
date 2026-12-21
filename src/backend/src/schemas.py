from pydantic import BaseModel, ConfigDict


class ORMModel(BaseModel):
    """Base for response schemas built from SQLAlchemy objects."""

    model_config = ConfigDict(from_attributes=True)


class Page[T](BaseModel):
    """A page of results with the total number of matching rows."""

    items: list[T]
    total: int
    limit: int
    offset: int


class Slice[T](BaseModel):
    """A page of results without a total count, for very large tables."""

    items: list[T]
    limit: int
    offset: int
    has_more: bool
