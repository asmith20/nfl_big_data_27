from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import REAL, ForeignKey, Index, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.database import Base

if TYPE_CHECKING:
    from src.games.models import Game
    from src.players.models import Player


class GameTracking(Base):
    """Frame-level player tracking from games, 10 Hz (game_tracking_<season>.csv).

    All seasons are loaded into this one table. `time` is the frame timestamp (UTC).
    """

    __tablename__ = "game_tracking"
    __table_args__ = (Index(None, "nfl_id", "game_id"),)

    game_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("games.game_id", ondelete="CASCADE"), primary_key=True
    )
    play_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=False)
    nfl_id: Mapped[int] = mapped_column(
        ForeignKey("players.nfl_id", ondelete="CASCADE"), primary_key=True
    )
    time: Mapped[datetime] = mapped_column(primary_key=True)
    x: Mapped[float] = mapped_column(REAL, comment="position along the long axis (yards)")
    y: Mapped[float] = mapped_column(REAL, comment="position along the short axis (yards)")
    s: Mapped[float] = mapped_column(REAL, comment="speed (yards/s)")
    a: Mapped[float] = mapped_column(REAL, comment="acceleration (yards/s^2)")
    dis: Mapped[float] = mapped_column(
        REAL, comment="distance travelled since previous frame (yards)"
    )
    o: Mapped[float] = mapped_column(REAL, comment="player orientation (degrees)")
    dir: Mapped[float] = mapped_column(REAL, comment="direction of motion (degrees)")
    event: Mapped[str | None] = mapped_column(
        String(32), comment="tagged play event on this frame, if any"
    )

    game: Mapped[Game] = relationship()
    player: Mapped[Player] = relationship()
