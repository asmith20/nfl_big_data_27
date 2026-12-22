import { keepPreviousData, useQuery } from '@tanstack/react-query'
import { Link, useLocation, useParams, useSearchParams } from 'react-router'

import { listPlayers, listPositions } from '../api/client'
import PlayerDetailPanel from '../components/PlayerDetailPanel'
import { DRAFT_YEARS } from '../constants'
import { useDebouncedValue } from '../hooks/useDebouncedValue'

const PAGE_SIZE = 25

export default function PlayerLookup() {
  const { nflId } = useParams()
  const location = useLocation()
  // Filters live in the URL so a search survives reloads and selecting a player.
  const [searchParams, setSearchParams] = useSearchParams()
  const name = searchParams.get('q') ?? ''
  const position = searchParams.get('pos') ?? ''
  const year = searchParams.get('year') ?? ''
  const page = Math.max(0, Number(searchParams.get('page') ?? 0) || 0)

  const debouncedName = useDebouncedValue(name.trim())

  function updateParam(key: string, value: string) {
    setSearchParams(
      (prev) => {
        const next = new URLSearchParams(prev)
        if (value) next.set(key, value)
        else next.delete(key)
        if (key !== 'page') next.delete('page')
        return next
      },
      { replace: true },
    )
  }

  const filters = {
    name: debouncedName || undefined,
    nfl_position: position || undefined,
    draft_year: year ? Number(year) : undefined,
    limit: PAGE_SIZE,
    offset: page * PAGE_SIZE,
  }
  const players = useQuery({
    queryKey: ['players', filters],
    queryFn: ({ signal }) => listPlayers(filters, signal),
    placeholderData: keepPreviousData,
  })

  // The list is fixed by the backend's NFLPosition enum, so fetch it once per session.
  const positions = useQuery({
    queryKey: ['positions'],
    queryFn: ({ signal }) => listPositions(signal),
    staleTime: Infinity,
  })

  const total = players.data?.total ?? 0
  const pageCount = Math.max(1, Math.ceil(total / PAGE_SIZE))
  const selectedId = nflId ? Number(nflId) : null

  return (
    <div className="page">
      <header className="page-header">
        <h1>Player Lookup</h1>
      </header>

      <div className="lookup">
        <section className="lookup-search">
          <div className="filters">
            <input
              type="search"
              className="input"
              placeholder="Search by name…"
              value={name}
              onChange={(e) => updateParam('q', e.target.value)}
              autoFocus
            />
            <div className="filter-row">
              <select
                className="input"
                value={position}
                onChange={(e) => updateParam('pos', e.target.value)}
                aria-label="Position"
                disabled={positions.isPending}
                title={positions.isError ? `Couldn't load positions: ${positions.error.message}` : undefined}
              >
                <option value="">All positions</option>
                {positions.data?.map((p) => (
                  <option key={p} value={p}>
                    {p}
                  </option>
                ))}
              </select>
              <select
                className="input"
                value={year}
                onChange={(e) => updateParam('year', e.target.value)}
                aria-label="Draft year"
              >
                <option value="">All draft years</option>
                {DRAFT_YEARS.map((y) => (
                  <option key={y} value={y}>
                    {y}
                  </option>
                ))}
              </select>
            </div>
          </div>

          {players.isError ? (
            <p className="error">Couldn't load players: {players.error.message}</p>
          ) : (
            <>
              <div className="results-meta muted">
                {players.isPending ? 'Loading…' : `${total} player${total === 1 ? '' : 's'}`}
              </div>
              <ul className={players.isPlaceholderData ? 'results stale' : 'results'}>
                {players.data?.items.map((player) => (
                  <li key={player.nfl_id}>
                    <Link
                      to={{ pathname: `/players/${player.nfl_id}`, search: location.search }}
                      className={player.nfl_id === selectedId ? 'result active' : 'result'}
                    >
                      <span className="result-name">{player.display_name}</span>
                      <span className="result-sub muted">
                        {player.nfl_position} · {player.college_name} · {player.draft_year}
                      </span>
                    </Link>
                  </li>
                ))}
              </ul>
              {pageCount > 1 && (
                <div className="pager">
                  <button
                    className="button"
                    disabled={page === 0}
                    onClick={() => updateParam('page', String(page - 1))}
                  >
                    Previous
                  </button>
                  <span className="muted">
                    Page {page + 1} of {pageCount}
                  </span>
                  <button
                    className="button"
                    disabled={page + 1 >= pageCount}
                    onClick={() => updateParam('page', String(page + 1))}
                  >
                    Next
                  </button>
                </div>
              )}
            </>
          )}
        </section>

        <section className="lookup-detail">
          {selectedId !== null && Number.isInteger(selectedId) ? (
            <PlayerDetailPanel nflId={selectedId} />
          ) : (
            <div className="placeholder">Select a player to see their stats.</div>
          )}
        </section>
      </div>
    </div>
  )
}
