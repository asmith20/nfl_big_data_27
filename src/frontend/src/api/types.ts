// Mirrors the backend's response schemas (src/backend/src/*/schemas.py).

export interface Page<T> {
  items: T[]
  total: number
  limit: number
  offset: number
}

// One of the backend's NFLPosition values; the full list comes from GET /positions.
export type NflPosition = string

export interface Player {
  nfl_id: number
  display_name: string
  draft_year: number
  nfl_position: NflPosition
  birth_date: string // ISO date
  college_name: string
  college_conference: string
  draft_round: number | null
  draft_pick_within_round: number | null
  draft_overall_pick: number | null
}

export interface CombineResult {
  nfl_id: number
  draft_year: number
  combine_position: string
  combine_height: number // inches
  combine_weight: number // pounds
  hand_size: number // inches
  arm_length: number // inches
  wing_span: number // inches
  ten_yd_split: number | null // seconds
  forty: number | null // seconds
  vertical: number | null // inches
  broad_jump: number | null // inches
  three_cone: number | null // seconds
  short_shuttle: number | null // seconds
  bench_reps: number | null
  ngs_athleticism_score: number
  ngs_college_production_score: number | null
  ngs_final_score: number | null
}

export interface CareerSuccesses {
  nfl_id: number
  career_offensive_snaps: number
  career_defensive_snaps: number
  career_special_teams_snaps: number
  career_games_active: number
  career_games_started: number
  ap_all_pro_1st_team: number
  ap_all_pro_2nd_team: number
  pro_bowl_original_ballot: number
}

export interface PlayerDetail extends Player {
  combine_result: CombineResult | null
  career_successes: CareerSuccesses | null
}

// --- Leaderboards (src/backend/src/leaderboards/schemas.py) ---

export type PositionGroup = 'defense' | 'pass_protection' | 'receiving'

export interface LeaderboardPosition {
  position: NflPosition
  group: PositionGroup
}

export interface LeaderboardRow {
  nfl_id: number
  display_name: string
  draft_year: number
  nfl_position: NflPosition
  games: number
  snaps: number
}

export interface DefenseRow extends LeaderboardRow {
  pass_rush_snaps: number
  pressures: number
  pressure_rate: number | null
  sacks: number
  tackles: number
  assists: number
  tackles_for_loss: number
  forced_fumbles: number
  avg_get_off: number | null
  coverage_snaps: number
  man_coverage_rate: number | null
}

export interface PassProtectionRow extends LeaderboardRow {
  pass_block_snaps: number
  pressures_allowed: number
  pressure_rate_allowed: number | null
  sacks_allowed: number
  avg_peak_pressure_probability: number | null
  avg_time_to_pressure: number | null // seconds
  avg_rushers_encountered: number | null
}

export interface ReceivingRow extends LeaderboardRow {
  routes: number
  targets: number
  receptions: number
  catch_rate: number | null
  receiving_yards: number
  yards_per_route: number | null
  yards_after_catch: number
  yac_over_expected: number | null
  avg_separation: number | null // yards
  rushes: number
  rushing_yards: number
  fumbles: number
}

export type Leaderboard =
  | { group: 'defense'; position: NflPosition; rows: DefenseRow[] }
  | { group: 'pass_protection'; position: NflPosition; rows: PassProtectionRow[] }
  | { group: 'receiving'; position: NflPosition; rows: ReceivingRow[] }
