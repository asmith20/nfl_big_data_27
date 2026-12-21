from datetime import datetime

from src.schemas import ORMModel


class GameTrackingRead(ORMModel):
    game_id: int
    play_id: int
    nfl_id: int
    time: datetime
    x: float
    y: float
    s: float
    a: float
    dis: float
    o: float
    dir: float
    event: str | None
