from datetime import date

from src.combine.schemas import CombineResultRead
from src.players.models import NFLPosition
from src.schemas import ORMModel


class PlayerRead(ORMModel):
    nfl_id: int
    display_name: str
    draft_year: int
    nfl_position: NFLPosition
    birth_date: date
    college_name: str
    college_conference: str
    draft_round: int | None
    draft_pick_within_round: int | None
    draft_overall_pick: int | None


class PlayerCareerSuccessesRead(ORMModel):
    nfl_id: int
    career_offensive_snaps: int
    career_defensive_snaps: int
    career_special_teams_snaps: int
    career_games_active: int
    career_games_started: int
    ap_all_pro_1st_team: int
    ap_all_pro_2nd_team: int
    pro_bowl_original_ballot: int


class PlayerDetail(PlayerRead):
    """A player with their combine results and career outcomes."""

    combine_result: CombineResultRead | None
    career_successes: PlayerCareerSuccessesRead | None
