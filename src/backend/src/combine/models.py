from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import REAL, ForeignKey, Index, SmallInteger, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.database import Base

if TYPE_CHECKING:
    from src.players.models import Player


class CombineResult(Base):
    """Combine measurements and drill results (combine_results.csv), 1:1 with Player.

    Lengths are in inches, weight in pounds, timed drills in seconds.
    Drill columns are NULL when the player did not participate.
    """

    __tablename__ = "combine_results"

    nfl_id: Mapped[int] = mapped_column(
        ForeignKey("players.nfl_id", ondelete="CASCADE"), primary_key=True, autoincrement=False
    )
    draft_year: Mapped[int] = mapped_column(SmallInteger, index=True)
    combine_position: Mapped[str] = mapped_column(String(3), index=True)
    combine_height: Mapped[float]
    combine_weight: Mapped[int] = mapped_column(SmallInteger)
    hand_size: Mapped[float]
    arm_length: Mapped[float]
    wing_span: Mapped[float]
    ten_yd_split: Mapped[float | None]
    forty: Mapped[float | None]
    vertical: Mapped[float | None]
    broad_jump: Mapped[int | None] = mapped_column(SmallInteger)
    three_cone: Mapped[float | None]
    short_shuttle: Mapped[float | None]
    bench_reps: Mapped[int | None] = mapped_column(SmallInteger)
    ngs_athleticism_score: Mapped[int] = mapped_column(SmallInteger)
    ngs_college_production_score: Mapped[int | None] = mapped_column(SmallInteger)
    ngs_final_score: Mapped[int | None] = mapped_column(SmallInteger)

    player: Mapped[Player] = relationship(back_populates="combine_result")


class CombineTracking(Base):
    """Frame-level tracking of combine drills (combine_tracking.csv), 10 Hz.

    `entity_type` is PLAYER or BALL; BALL rows carry the nfl_id of the player
    running the drill. Units match the game tracking data (yards, yards/s, degrees).
    """

    __tablename__ = "combine_tracking"
    __table_args__ = (Index(None, "drill_type", "draft_year"),)

    nfl_id: Mapped[int] = mapped_column(
        ForeignKey("players.nfl_id", ondelete="CASCADE"), primary_key=True, autoincrement=False
    )
    event_id: Mapped[str] = mapped_column(String(32), primary_key=True)
    entity_type: Mapped[str] = mapped_column(String(8), primary_key=True)
    time: Mapped[datetime] = mapped_column(primary_key=True)
    draft_year: Mapped[int] = mapped_column(SmallInteger)
    drill_type: Mapped[str] = mapped_column(String(32))
    drill_name: Mapped[str] = mapped_column(String(64))
    attempt: Mapped[int] = mapped_column(SmallInteger)
    x: Mapped[float] = mapped_column(REAL)
    y: Mapped[float] = mapped_column(REAL)
    s: Mapped[float] = mapped_column(REAL, comment="speed (yards/s)")
    a: Mapped[float] = mapped_column(REAL, comment="acceleration (yards/s^2)")
    dis: Mapped[float] = mapped_column(
        REAL, comment="distance travelled since previous frame (yards)"
    )
    dir: Mapped[float] = mapped_column(REAL, comment="direction of motion (degrees)")

    player: Mapped[Player] = relationship()
