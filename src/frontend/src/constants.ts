export const DRAFT_YEARS = [2023, 2024, 2025] as const

/** NFL seasons covered by the game data. */
export const SEASONS = [2023, 2024, 2025] as const

export const SEASON_TYPES = [
  { value: 'REG', label: 'Regular season' },
  { value: 'POST', label: 'Postseason' },
  { value: 'PRE', label: 'Preseason' },
] as const
