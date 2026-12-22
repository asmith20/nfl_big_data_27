from enum import StrEnum
from typing import Annotated, Literal

from pydantic import BaseModel, Field

from src.players.models import NFLPosition


class PositionGroup(StrEnum):
    """Which set of metrics a position's leaderboard shows."""

    DEFENSE = "defense"
    PASS_PROTECTION = "pass_protection"
    RECEIVING = "receiving"


class LeaderboardPosition(BaseModel):
    position: NFLPosition
    group: PositionGroup


class LeaderboardRow(BaseModel):
    """One player's totals over every non-nullified play they were on the field for."""

    nfl_id: int
    display_name: str
    draft_year: int
    nfl_position: NFLPosition
    games: int
    snaps: int


class DefenseRow(LeaderboardRow):
    pass_rush_snaps: int
    pressures: int
    pressure_rate: float | None = Field(description="pressures per pass-rush snap")
    sacks: float
    tackles: int
    assists: int
    tackles_for_loss: int
    forced_fumbles: int
    avg_get_off: float | None
    coverage_snaps: int
    man_coverage_rate: float | None = Field(description="share of coverage snaps in man")


class PassProtectionRow(LeaderboardRow):
    pass_block_snaps: int
    pressures_allowed: int
    pressure_rate_allowed: float | None = Field(description="pressures per pass-block snap")
    sacks_allowed: float
    avg_peak_pressure_probability: float | None
    avg_time_to_pressure: float | None = Field(description="seconds, on pressures allowed")
    avg_rushers_encountered: float | None


class ReceivingRow(LeaderboardRow):
    routes: int
    targets: int
    receptions: int
    catch_rate: float | None
    receiving_yards: int
    yards_per_route: float | None
    yards_after_catch: int
    yac_over_expected: float | None = Field(
        description="yards after catch minus expected, on catches that have both"
    )
    avg_separation: float | None = Field(description="yards from nearest defender at the throw")
    rushes: int
    rushing_yards: int
    fumbles: int


class DefenseLeaderboard(BaseModel):
    group: Literal[PositionGroup.DEFENSE]
    position: NFLPosition
    rows: list[DefenseRow]


class PassProtectionLeaderboard(BaseModel):
    group: Literal[PositionGroup.PASS_PROTECTION]
    position: NFLPosition
    rows: list[PassProtectionRow]


class ReceivingLeaderboard(BaseModel):
    group: Literal[PositionGroup.RECEIVING]
    position: NFLPosition
    rows: list[ReceivingRow]


Leaderboard = Annotated[
    DefenseLeaderboard | PassProtectionLeaderboard | ReceivingLeaderboard,
    Field(discriminator="group"),
]
