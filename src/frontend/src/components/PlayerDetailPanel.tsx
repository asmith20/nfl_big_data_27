import { useQuery } from '@tanstack/react-query'

import { ApiError, getPlayer } from '../api/client'
import type { PlayerDetail } from '../api/types'
import { age, count, feetInches, inches, longDate, orDash, seconds } from '../format'

interface Stat {
  label: string
  value: string
}

function StatGrid({ title, stats }: { title: string; stats: Stat[] }) {
  return (
    <section className="stat-section">
      <h3>{title}</h3>
      <dl className="stat-grid">
        {stats.map((stat) => (
          <div key={stat.label} className="stat">
            <dt>{stat.label}</dt>
            <dd>{stat.value}</dd>
          </div>
        ))}
      </dl>
    </section>
  )
}

function draftSummary(player: PlayerDetail): string {
  if (player.draft_round === null) return `Undrafted (${player.draft_year})`
  return (
    `${player.draft_year} · Round ${player.draft_round}, pick ${player.draft_pick_within_round}` +
    ` (#${player.draft_overall_pick} overall)`
  )
}

export default function PlayerDetailPanel({ nflId }: { nflId: number }) {
  const query = useQuery({
    queryKey: ['player', nflId],
    queryFn: ({ signal }) => getPlayer(nflId, signal),
  })

  if (query.isPending) return <div className="placeholder">Loading…</div>
  if (query.isError) {
    const notFound = query.error instanceof ApiError && query.error.status === 404
    return (
      <p className="error">
        {notFound ? 'Player not found.' : `Couldn't load player: ${query.error.message}`}
      </p>
    )
  }

  const player = query.data
  const combine = player.combine_result
  const career = player.career_successes

  return (
    <article className="player-card">
      <header className="player-header">
        <h2>{player.display_name}</h2>
        <div className="player-tags">
          <span className="tag">{player.nfl_position}</span>
          {combine && combine.combine_position !== player.nfl_position && (
            <span className="tag tag-muted" title="Position at the combine">
              Combine: {combine.combine_position}
            </span>
          )}
        </div>
        <dl className="player-facts">
          <div>
            <dt>College</dt>
            <dd>
              {player.college_name} <span className="muted">({player.college_conference})</span>
            </dd>
          </div>
          <div>
            <dt>Draft</dt>
            <dd>{draftSummary(player)}</dd>
          </div>
          <div>
            <dt>Born</dt>
            <dd>
              {longDate(player.birth_date)}{' '}
              <span className="muted">(age {age(player.birth_date)})</span>
            </dd>
          </div>
        </dl>
      </header>

      {combine ? (
        <>
          <StatGrid
            title="Measurables"
            stats={[
              { label: 'Height', value: feetInches(combine.combine_height) },
              { label: 'Weight', value: `${combine.combine_weight} lb` },
              { label: 'Hand size', value: inches(combine.hand_size) },
              { label: 'Arm length', value: inches(combine.arm_length) },
              { label: 'Wingspan', value: inches(combine.wing_span) },
            ]}
          />
          <StatGrid
            title="Combine drills"
            stats={[
              { label: '40-yard dash', value: orDash(combine.forty, seconds) },
              { label: '10-yard split', value: orDash(combine.ten_yd_split, seconds) },
              { label: 'Vertical', value: orDash(combine.vertical, inches) },
              { label: 'Broad jump', value: orDash(combine.broad_jump, feetInches) },
              { label: '3-cone', value: orDash(combine.three_cone, seconds) },
              { label: 'Short shuttle', value: orDash(combine.short_shuttle, seconds) },
              { label: 'Bench reps', value: orDash(combine.bench_reps, String) },
            ]}
          />
          <StatGrid
            title="Next Gen Stats scores"
            stats={[
              { label: 'Athleticism', value: String(combine.ngs_athleticism_score) },
              {
                label: 'College production',
                value: orDash(combine.ngs_college_production_score, String),
              },
              { label: 'Final', value: orDash(combine.ngs_final_score, String) },
            ]}
          />
        </>
      ) : (
        <p className="muted">No combine results.</p>
      )}

      {career ? (
        <StatGrid
          title="Career"
          stats={[
            { label: 'Games active', value: count(career.career_games_active) },
            { label: 'Games started', value: count(career.career_games_started) },
            { label: 'Offensive snaps', value: count(career.career_offensive_snaps) },
            { label: 'Defensive snaps', value: count(career.career_defensive_snaps) },
            { label: 'Special teams snaps', value: count(career.career_special_teams_snaps) },
            { label: 'AP All-Pro 1st team', value: count(career.ap_all_pro_1st_team) },
            { label: 'AP All-Pro 2nd team', value: count(career.ap_all_pro_2nd_team) },
            { label: 'Pro Bowls', value: count(career.pro_bowl_original_ballot) },
          ]}
        />
      ) : (
        <p className="muted">No career data.</p>
      )}
    </article>
  )
}
