import { keepPreviousData, useQuery } from '@tanstack/react-query'
import { Link, useSearchParams } from 'react-router'

import { getLeaderboard, listLeaderboardPositions } from '../api/client'
import type {
  DefenseRow,
  LeaderboardRow,
  NflPosition,
  PassProtectionRow,
  PositionGroup,
  ReceivingRow,
} from '../api/types'
import { SEASON_TYPES, SEASONS } from '../constants'
import { count, decimal, percent, signed } from '../format'

// --- Column definitions ------------------------------------------------------------------

type NumericKey<R> = { [K in keyof R]: R[K] extends number | null ? K : never }[keyof R] & string

interface Column<R> {
  key: NumericKey<R>
  label: string
  /** Shown as a tooltip on the header. */
  description?: string
  format: (value: number) => string
  /** The first click sorts ascending instead of descending. */
  lowerIsBetter?: boolean
}

interface GroupConfig<R extends LeaderboardRow> {
  label: string
  columns: Column<R>[]
  /** The volume stat the "minimum" filter applies to. */
  qualifier: { key: NumericKey<R>; label: string }
  defaultSort: (position: NflPosition) => NumericKey<R>
}

const oneDecimal = (v: number) => decimal(v, 1)

function baseColumns<R extends LeaderboardRow>(withSnaps: boolean): Column<R>[] {
  // LeaderboardRow's fields exist on every R, but TypeScript can't prove the key type.
  const games: Column<R> = {
    key: 'games' as NumericKey<R>,
    label: 'G',
    description: 'Games played',
    format: count,
  }
  const snaps: Column<R> = {
    key: 'snaps' as NumericKey<R>,
    label: 'Snaps',
    description: 'Plays on the field',
    format: count,
  }
  return withSnaps ? [games, snaps] : [games]
}

const RECEIVING: GroupConfig<ReceivingRow> = {
  label: 'Receivers & ball carriers',
  columns: [
    ...baseColumns<ReceivingRow>(false),
    { key: 'routes', label: 'Routes', description: 'Routes run', format: count },
    { key: 'targets', label: 'Tgt', description: 'Targets', format: count },
    { key: 'receptions', label: 'Rec', description: 'Receptions', format: count },
    { key: 'catch_rate', label: 'Catch %', description: 'Receptions per target', format: percent },
    { key: 'receiving_yards', label: 'Rec yds', description: 'Receiving yards', format: count },
    {
      key: 'yards_per_route',
      label: 'Yds/route',
      description: 'Receiving yards per route run',
      format: decimal,
    },
    { key: 'yards_after_catch', label: 'YAC', description: 'Yards after catch', format: count },
    {
      key: 'yac_over_expected',
      label: 'YAC vs exp',
      description: 'Yards after catch minus expected yards after catch, summed over catches',
      format: signed,
    },
    {
      key: 'avg_separation',
      label: 'Sep',
      description: 'Average yards of separation from the nearest defender when the pass is thrown',
      format: decimal,
    },
    { key: 'rushes', label: 'Rush', description: 'Rushing attempts', format: count },
    { key: 'rushing_yards', label: 'Rush yds', description: 'Rushing yards', format: count },
    { key: 'fumbles', label: 'Fum', description: 'Fumbles', format: count, lowerIsBetter: true },
  ],
  qualifier: { key: 'routes', label: 'routes' },
  defaultSort: () => 'receiving_yards',
}

const PASS_PROTECTION: GroupConfig<PassProtectionRow> = {
  label: 'Offensive line',
  columns: [
    ...baseColumns<PassProtectionRow>(true),
    { key: 'pass_block_snaps', label: 'PB snaps', description: 'Pass-blocking snaps', format: count },
    {
      key: 'pressures_allowed',
      label: 'Pressures',
      description: 'Pressures allowed',
      format: count,
      lowerIsBetter: true,
    },
    {
      key: 'pressure_rate_allowed',
      label: 'Pressure %',
      description: 'Pressures allowed per pass-blocking snap',
      format: percent,
      lowerIsBetter: true,
    },
    {
      key: 'sacks_allowed',
      label: 'Sacks',
      description: 'Sacks allowed (shared sacks count as fractions)',
      format: oneDecimal,
      lowerIsBetter: true,
    },
    {
      key: 'avg_peak_pressure_probability',
      label: 'Peak pressure prob',
      description: 'Average peak probability of allowing a pressure, per pass-blocking snap',
      format: percent,
      lowerIsBetter: true,
    },
    {
      key: 'avg_time_to_pressure',
      label: 'Time to pressure',
      description: 'Average seconds from the snap to the pressure, on pressures allowed',
      format: (v) => `${decimal(v)}s`,
    },
    {
      key: 'avg_rushers_encountered',
      label: 'Rushers faced',
      description: 'Average pass rushers encountered per pass-blocking snap',
      format: decimal,
    },
  ],
  qualifier: { key: 'pass_block_snaps', label: 'pass-block snaps' },
  defaultSort: () => 'pressure_rate_allowed',
}

const PASS_RUSH_POSITIONS = new Set(['DE', 'DT', 'NT', 'OLB'])

const DEFENSE: GroupConfig<DefenseRow> = {
  label: 'Defense',
  columns: [
    ...baseColumns<DefenseRow>(true),
    { key: 'pass_rush_snaps', label: 'Rush snaps', description: 'Pass-rush snaps', format: count },
    { key: 'pressures', label: 'Pressures', description: 'QB pressures', format: count },
    {
      key: 'pressure_rate',
      label: 'Pressure %',
      description: 'Pressures per pass-rush snap',
      format: percent,
    },
    {
      key: 'sacks',
      label: 'Sacks',
      description: 'Sacks (shared sacks count as halves)',
      format: oneDecimal,
    },
    { key: 'tackles', label: 'Tkl', description: 'Solo tackles', format: count },
    { key: 'assists', label: 'Ast', description: 'Assisted tackles', format: count },
    { key: 'tackles_for_loss', label: 'TFL', description: 'Tackles for loss', format: count },
    { key: 'forced_fumbles', label: 'FF', description: 'Forced fumbles', format: count },
    {
      key: 'avg_get_off',
      label: 'Get-off',
      description: 'Average get-off time at the snap on rushes (lower is quicker)',
      format: decimal,
      lowerIsBetter: true,
    },
    {
      key: 'coverage_snaps',
      label: 'Cov snaps',
      description: 'Snaps with a coverage assignment',
      format: count,
    },
    {
      key: 'man_coverage_rate',
      label: 'Man %',
      description: 'Share of coverage snaps in man coverage',
      format: percent,
    },
  ],
  qualifier: { key: 'snaps', label: 'snaps' },
  defaultSort: (position) => (PASS_RUSH_POSITIONS.has(position) ? 'pressures' : 'tackles'),
}

const GROUPS = {
  receiving: RECEIVING,
  pass_protection: PASS_PROTECTION,
  defense: DEFENSE,
} satisfies Record<PositionGroup, unknown>

const GROUP_ORDER: PositionGroup[] = ['receiving', 'pass_protection', 'defense']

const MINIMUMS = [0, 50, 100, 250, 500]
const DEFAULT_MINIMUM = 100

type SortDir = 'asc' | 'desc'

// --- Page -------------------------------------------------------------------------------

export default function PositionalLeaderboard() {
  // Selections live in the URL so a leaderboard survives reloads and can be shared.
  const [searchParams, setSearchParams] = useSearchParams()
  const position = searchParams.get('pos') ?? ''
  const season = searchParams.get('season') ?? ''
  const seasonType = searchParams.get('type') ?? ''
  const minimumParam = Number(searchParams.get('min'))
  const minimum =
    searchParams.has('min') && MINIMUMS.includes(minimumParam) ? minimumParam : DEFAULT_MINIMUM
  const sort = searchParams.get('sort') ?? ''
  const dir: SortDir = searchParams.get('dir') === 'asc' ? 'asc' : 'desc'

  function updateParams(changes: Record<string, string | null>) {
    setSearchParams(
      (prev) => {
        const next = new URLSearchParams(prev)
        for (const [key, value] of Object.entries(changes)) {
          if (value) next.set(key, value)
          else next.delete(key)
        }
        return next
      },
      { replace: true },
    )
  }

  const positions = useQuery({
    queryKey: ['leaderboard-positions'],
    queryFn: ({ signal }) => listLeaderboardPositions(signal),
    staleTime: Infinity,
  })

  const filters = {
    season: season ? Number(season) : undefined,
    season_type: seasonType || undefined,
  }
  const leaderboard = useQuery({
    queryKey: ['leaderboard', position, filters],
    queryFn: ({ signal }) => getLeaderboard(position, filters, signal),
    enabled: Boolean(position),
    placeholderData: keepPreviousData,
  })

  const tableProps = {
    position,
    minimum,
    sort,
    dir,
    stale: leaderboard.isPlaceholderData,
    onSort: (key: string, nextDir: SortDir) => updateParams({ sort: key, dir: nextDir }),
  }
  const data = leaderboard.data

  return (
    <div className="page">
      <header className="page-header">
        <h1>Positional Leaderboard</h1>
        <p className="muted">
          Per-player totals from tracked plays (excluding plays nullified by penalty). Click a column
          header to sort.
        </p>
      </header>

      <div className="leaderboard-controls">
        <select
          className="input"
          value={position}
          // A new position may use different metrics, so reset the sort.
          onChange={(e) => updateParams({ pos: e.target.value, sort: null, dir: null })}
          aria-label="Position"
          disabled={positions.isPending}
          title={positions.isError ? `Couldn't load positions: ${positions.error.message}` : undefined}
        >
          <option value="">Select a position…</option>
          {GROUP_ORDER.map((group) => (
            <optgroup key={group} label={GROUPS[group].label}>
              {positions.data
                ?.filter((p) => p.group === group)
                .map((p) => (
                  <option key={p.position} value={p.position}>
                    {p.position}
                  </option>
                ))}
            </optgroup>
          ))}
        </select>
        <select
          className="input"
          value={season}
          onChange={(e) => updateParams({ season: e.target.value })}
          aria-label="Season"
        >
          <option value="">All seasons</option>
          {SEASONS.map((s) => (
            <option key={s} value={s}>
              {s}
            </option>
          ))}
        </select>
        <select
          className="input"
          value={seasonType}
          onChange={(e) => updateParams({ type: e.target.value })}
          aria-label="Season type"
        >
          <option value="">All game types</option>
          {SEASON_TYPES.map((t) => (
            <option key={t.value} value={t.value}>
              {t.label}
            </option>
          ))}
        </select>
        <select
          className="input"
          value={minimum}
          onChange={(e) => updateParams({ min: e.target.value })}
          aria-label="Minimum volume"
        >
          {MINIMUMS.map((m) => (
            <option key={m} value={m}>
              {m === 0
                ? 'No minimum'
                : `Min ${m} ${data ? GROUPS[data.group].qualifier.label : 'snaps'}`}
            </option>
          ))}
        </select>
      </div>

      {!position ? (
        <div className="placeholder">Select a position to see its leaderboard.</div>
      ) : leaderboard.isError ? (
        <p className="error">Couldn't load the leaderboard: {leaderboard.error.message}</p>
      ) : !data ? (
        <p className="muted">Loading…</p>
      ) : data.group === 'receiving' ? (
        <LeaderboardTable rows={data.rows} config={GROUPS.receiving} {...tableProps} />
      ) : data.group === 'pass_protection' ? (
        <LeaderboardTable rows={data.rows} config={GROUPS.pass_protection} {...tableProps} />
      ) : (
        <LeaderboardTable rows={data.rows} config={GROUPS.defense} {...tableProps} />
      )}
    </div>
  )
}

// --- Table ------------------------------------------------------------------------------

interface LeaderboardTableProps<R extends LeaderboardRow> {
  rows: R[]
  config: GroupConfig<R>
  position: NflPosition
  minimum: number
  sort: string
  dir: SortDir
  stale: boolean
  onSort: (key: string, dir: SortDir) => void
}

function LeaderboardTable<R extends LeaderboardRow>({
  rows,
  config,
  position,
  minimum,
  sort,
  dir,
  stale,
  onSort,
}: LeaderboardTableProps<R>) {
  const { columns, qualifier } = config
  const sortColumn = columns.find((c) => c.key === sort)
  const sortKey = sortColumn?.key ?? config.defaultSort(position)
  // Without an explicit sort in the URL, use the column's natural direction.
  const sortDir: SortDir = sortColumn
    ? dir
    : columns.find((c) => c.key === sortKey)?.lowerIsBetter
      ? 'asc'
      : 'desc'

  const qualified = rows.filter((r) => (r[qualifier.key] as number) >= minimum)
  const sorted = [...qualified].sort((a, b) => {
    const x = a[sortKey] as number | null
    const y = b[sortKey] as number | null
    // Missing values always sink to the bottom.
    if (x === null || y === null) return x === y ? 0 : x === null ? 1 : -1
    const diff = sortDir === 'asc' ? x - y : y - x
    return diff || a.display_name.localeCompare(b.display_name)
  })

  function handleSort(column: Column<R>) {
    if (column.key === sortKey) onSort(column.key, sortDir === 'asc' ? 'desc' : 'asc')
    else onSort(column.key, column.lowerIsBetter ? 'asc' : 'desc')
  }

  const hidden = rows.length - qualified.length

  return (
    <>
      <div className="results-meta muted">
        {sorted.length} player{sorted.length === 1 ? '' : 's'}
        {hidden > 0 && ` · ${hidden} hidden with fewer than ${minimum} ${qualifier.label}`}
      </div>
      {sorted.length === 0 ? (
        <div className="placeholder">
          {rows.length === 0
            ? 'No tracked plays for this position with these filters.'
            : 'No players meet the minimum. Try a lower one.'}
        </div>
      ) : (
        <div className={stale ? 'table-wrap stale' : 'table-wrap'}>
          <table className="leaderboard">
            <thead>
              <tr>
                <th className="rank">#</th>
                <th className="player-col">Player</th>
                <th className="text-col">Draft</th>
                {columns.map((column) => {
                  const active = column.key === sortKey
                  return (
                    <th
                      key={column.key}
                      aria-sort={active ? (sortDir === 'asc' ? 'ascending' : 'descending') : 'none'}
                    >
                      <button
                        type="button"
                        className={active ? 'sort-button active' : 'sort-button'}
                        title={column.description}
                        onClick={() => handleSort(column)}
                      >
                        {column.label}
                        <span className="sort-indicator" aria-hidden>
                          {active ? (sortDir === 'asc' ? '▲' : '▼') : ''}
                        </span>
                      </button>
                    </th>
                  )
                })}
              </tr>
            </thead>
            <tbody>
              {sorted.map((row, index) => (
                <tr key={row.nfl_id}>
                  <td className="rank muted">{index + 1}</td>
                  <td className="player-col">
                    <Link to={`/players/${row.nfl_id}`}>{row.display_name}</Link>
                  </td>
                  <td className="text-col muted">{row.draft_year}</td>
                  {columns.map((column) => {
                    const value = row[column.key] as number | null
                    return (
                      <td key={column.key} className={column.key === sortKey ? 'sorted' : undefined}>
                        {value === null ? '–' : column.format(value)}
                      </td>
                    )
                  })}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </>
  )
}
