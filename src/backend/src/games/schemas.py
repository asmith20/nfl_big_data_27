from src.schemas import ORMModel


class GameRead(ORMModel):
    game_id: int
    game_key: int
    season: int
    season_type: str
    week: int
    home_team_abbr: str
    visitor_team_abbr: str


class PlayerPlayRead(ORMModel):
    game_id: int
    play_id: int
    nfl_id: int
    team_abbr: str
    lined_up_position: str | None

    # Play context
    play_description: str
    quarter: int
    down: int
    yards_to_go: int
    possession_team: str
    yardline_side: str | None
    yardline_number: int
    game_clock: str
    pre_snap_home_score: int
    pre_snap_visitor_score: int
    play_direction: str | None
    pre_snap_home_team_win_probability: float | None
    pre_snap_visitor_team_win_probability: float | None
    home_team_win_probability_added: float | None
    visitor_team_win_probability_added: float | None
    expected_points_added: float
    expected_points: float
    offense_formation: str | None
    receiver_alignment: str | None
    pass_result: str | None
    pass_length: int | None
    play_nullified_by_penalty: bool
    penalty_yards: int | None
    pre_penalty_yards_gained: int
    yards_gained: int
    team_coverage_man_zone: str | None
    team_coverage_type: str | None

    # Player stats on the play
    in_motion_at_ball_snap: bool | None
    target: bool
    rec_yards: int | None
    rush_yards: int | None
    yards_after_catch: int | None
    fumble: int | None
    fumble_lost: int | None
    route_ran: str | None
    separation_at_pass_forward: float | None
    cushion: float | None
    expected_yards_after_catch: float | None

    # Pass blocking
    dropback_duration: float | None
    extended_sack_allowed: float | None
    pass_rushers_encountered: int | None
    peak_pressure_probability_allowed: float | None
    pressure_allowed: bool | None
    sack_allowed: float | None
    time_to_pressure_allowed: float | None

    # Pass rush / defense
    quick_pressure: bool | None
    unblocked_pressure: bool | None
    blitzing: bool | None
    player_get_off: float | None
    sack: float | None
    tackle: int | None
    assist: int | None
    caused_forced_fumble: int | None
    recovered_fumble: bool | None
    tackle_for_loss: bool | None
    time_to_pressure: float | None
    time_to_qb_hurry: float | None
    coverage_assignment: str | None
    coverage_assignment_at_snap: str | None
