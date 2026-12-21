from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, Integer, SmallInteger, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.database import Base

if TYPE_CHECKING:
    from src.players.models import Player


class Game(Base):
    """One row per game (games.csv)."""

    __tablename__ = "games"

    game_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=False)
    game_key: Mapped[int] = mapped_column(unique=True)
    season: Mapped[int] = mapped_column(SmallInteger, index=True)
    season_type: Mapped[str] = mapped_column(String(4), comment="PRE, REG or POST")
    week: Mapped[int] = mapped_column(SmallInteger)
    home_team_abbr: Mapped[str] = mapped_column(String(3))
    visitor_team_abbr: Mapped[str] = mapped_column(String(3))

    player_plays: Mapped[list[PlayerPlay]] = relationship(back_populates="game")


class PlayerPlay(Base):
    """Per-player, per-play stats with play context (player_play.csv).

    Play-level columns (down, score, formation, EPA, ...) are repeated for every
    player on the play, mirroring the source file.
    """

    __tablename__ = "player_play"

    game_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("games.game_id", ondelete="CASCADE"), primary_key=True
    )
    play_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=False)
    nfl_id: Mapped[int] = mapped_column(
        ForeignKey("players.nfl_id", ondelete="CASCADE"), primary_key=True, index=True
    )
    team_abbr: Mapped[str] = mapped_column(String(3))
    lined_up_position: Mapped[str | None] = mapped_column(String(16))

    # Play context
    play_description: Mapped[str] = mapped_column(Text)
    quarter: Mapped[int] = mapped_column(SmallInteger)
    down: Mapped[int] = mapped_column(SmallInteger)
    yards_to_go: Mapped[int] = mapped_column(SmallInteger)
    possession_team: Mapped[str] = mapped_column(String(3))
    yardline_side: Mapped[str | None] = mapped_column(String(3))
    yardline_number: Mapped[int] = mapped_column(SmallInteger)
    game_clock: Mapped[str] = mapped_column(String(5), comment="MM:SS remaining in quarter")
    pre_snap_home_score: Mapped[int] = mapped_column(SmallInteger)
    pre_snap_visitor_score: Mapped[int] = mapped_column(SmallInteger)
    play_direction: Mapped[str | None] = mapped_column(String(5))
    pre_snap_home_team_win_probability: Mapped[float | None]
    pre_snap_visitor_team_win_probability: Mapped[float | None]
    home_team_win_probability_added: Mapped[float | None]
    # Source column is misspelled "visitor_team_win_probility_added".
    visitor_team_win_probability_added: Mapped[float | None]
    expected_points_added: Mapped[float]
    expected_points: Mapped[float]
    offense_formation: Mapped[str | None] = mapped_column(String(16))
    receiver_alignment: Mapped[str | None] = mapped_column(String(3))
    pass_result: Mapped[str | None] = mapped_column(String(2))
    pass_length: Mapped[int | None] = mapped_column(SmallInteger)
    play_nullified_by_penalty: Mapped[bool] = mapped_column(comment="Source values Y/N")
    penalty_yards: Mapped[int | None] = mapped_column(SmallInteger)
    pre_penalty_yards_gained: Mapped[int] = mapped_column(SmallInteger)
    yards_gained: Mapped[int] = mapped_column(SmallInteger)
    team_coverage_man_zone: Mapped[str | None] = mapped_column(String(16))
    team_coverage_type: Mapped[str | None] = mapped_column(String(16))

    # Player stats on the play
    in_motion_at_ball_snap: Mapped[bool | None]
    target: Mapped[bool]
    rec_yards: Mapped[int | None] = mapped_column(SmallInteger)
    rush_yards: Mapped[int | None] = mapped_column(SmallInteger)
    yards_after_catch: Mapped[int | None] = mapped_column(SmallInteger)
    fumble: Mapped[int | None] = mapped_column(SmallInteger)
    fumble_lost: Mapped[int | None] = mapped_column(SmallInteger)
    route_ran: Mapped[str | None] = mapped_column(String(16))
    separation_at_pass_forward: Mapped[float | None]
    cushion: Mapped[float | None]
    expected_yards_after_catch: Mapped[float | None]

    # Pass blocking
    dropback_duration: Mapped[float | None]
    extended_sack_allowed: Mapped[float | None]
    pass_rushers_encountered: Mapped[int | None] = mapped_column(SmallInteger)
    peak_pressure_probability_allowed: Mapped[float | None]
    pressure_allowed: Mapped[bool | None]
    sack_allowed: Mapped[float | None]
    time_to_pressure_allowed: Mapped[float | None]

    # Pass rush / defense
    quick_pressure: Mapped[bool | None]
    unblocked_pressure: Mapped[bool | None]
    blitzing: Mapped[bool | None]
    player_get_off: Mapped[float | None]
    sack: Mapped[float | None]
    tackle: Mapped[int | None] = mapped_column(SmallInteger)
    assist: Mapped[int | None] = mapped_column(SmallInteger)
    caused_forced_fumble: Mapped[int | None] = mapped_column(SmallInteger)
    recovered_fumble: Mapped[bool | None]
    tackle_for_loss: Mapped[bool | None]
    time_to_pressure: Mapped[float | None]
    time_to_qb_hurry: Mapped[float | None]
    coverage_assignment: Mapped[str | None] = mapped_column(String(32))
    coverage_assignment_at_snap: Mapped[str | None] = mapped_column(String(32))

    game: Mapped[Game] = relationship(back_populates="player_plays")
    player: Mapped[Player] = relationship()
