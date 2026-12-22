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
