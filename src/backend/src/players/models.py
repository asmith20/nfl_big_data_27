from datetime import date
from enum import StrEnum
from typing import TYPE_CHECKING

from sqlalchemy import Enum, ForeignKey, SmallInteger, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.database import Base

if TYPE_CHECKING:
    from src.combine.models import CombineResult


class NFLPosition(StrEnum):
    """A player's NFL roster position, as abbreviated in players.csv."""

    # Offense
    QB = "QB"
    RB = "RB"
    FB = "FB"
    WR = "WR"
    TE = "TE"
    T = "T"
    G = "G"
    C = "C"
    # Defense
    DE = "DE"
    DT = "DT"
    NT = "NT"
    OLB = "OLB"
    ILB = "ILB"
    MLB = "MLB"
    LB = "LB"
    CB = "CB"
    FS = "FS"
    SS = "SS"
    DB = "DB"
    # Special teams
    K = "K"
    P = "P"
    LS = "LS"


class Player(Base):
    """One row per drafted/combine prospect (players.csv)."""

    __tablename__ = "players"

    nfl_id: Mapped[int] = mapped_column(primary_key=True, autoincrement=False)
    display_name: Mapped[str] = mapped_column(String(64))
    draft_year: Mapped[int] = mapped_column(SmallInteger, index=True)
    nfl_position: Mapped[NFLPosition] = mapped_column(
        Enum(NFLPosition, name="nfl_position", values_callable=lambda e: [m.value for m in e]),
        index=True,
    )
    birth_date: Mapped[date]
    college_name: Mapped[str] = mapped_column(String(64))
    college_conference: Mapped[str] = mapped_column(String(64))
    # Draft columns are NULL for undrafted players.
    draft_round: Mapped[int | None] = mapped_column(SmallInteger)
    draft_pick_within_round: Mapped[int | None] = mapped_column(SmallInteger)
    draft_overall_pick: Mapped[int | None] = mapped_column(SmallInteger)

    career_successes: Mapped[PlayerCareerSuccesses | None] = relationship(back_populates="player")
    combine_result: Mapped[CombineResult | None] = relationship(back_populates="player")


class PlayerCareerSuccesses(Base):
    """NFL career outcomes per player (player_career_successes.csv), 1:1 with Player."""

    __tablename__ = "player_career_successes"

    nfl_id: Mapped[int] = mapped_column(
        ForeignKey("players.nfl_id", ondelete="CASCADE"), primary_key=True, autoincrement=False
    )
    career_offensive_snaps: Mapped[int]
    career_defensive_snaps: Mapped[int]
    career_special_teams_snaps: Mapped[int]
    career_games_active: Mapped[int] = mapped_column(SmallInteger)
    career_games_started: Mapped[int] = mapped_column(SmallInteger)
    ap_all_pro_1st_team: Mapped[int] = mapped_column(SmallInteger)
    ap_all_pro_2nd_team: Mapped[int] = mapped_column(SmallInteger)
    pro_bowl_original_ballot: Mapped[int] = mapped_column(SmallInteger)

    player: Mapped[Player] = relationship(back_populates="career_successes")
