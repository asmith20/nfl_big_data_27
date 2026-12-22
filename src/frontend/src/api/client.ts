import type { NflPosition, Page, Player, PlayerDetail } from './types'

// Proxied to the backend by Vite (see vite.config.ts).
const API_BASE = '/api'

export class ApiError extends Error {
  readonly status: number

  constructor(status: number, message: string) {
    super(message)
    this.status = status
  }
}

type QueryParams = Record<string, string | number | undefined | null>

async function get<T>(path: string, params: QueryParams = {}, signal?: AbortSignal): Promise<T> {
  const search = new URLSearchParams()
  for (const [key, value] of Object.entries(params)) {
    if (value !== undefined && value !== null && value !== '') search.set(key, String(value))
  }
  const query = search.size ? `?${search}` : ''
  const response = await fetch(`${API_BASE}${path}${query}`, { signal })
  if (!response.ok) {
    let detail = response.statusText
    try {
      const body = await response.json()
      if (typeof body?.detail === 'string') detail = body.detail
    } catch {
      // Body wasn't JSON; keep the status text.
    }
    throw new ApiError(response.status, detail)
  }
  return response.json() as Promise<T>
}

export interface PlayerFilters {
  name?: string
  nfl_position?: NflPosition
  draft_year?: number
  limit?: number
  offset?: number
}

export function listPlayers(filters: PlayerFilters, signal?: AbortSignal) {
  return get<Page<Player>>('/players', { ...filters }, signal)
}

export function getPlayer(nflId: number, signal?: AbortSignal) {
  return get<PlayerDetail>(`/players/${nflId}`, {}, signal)
}

/** Every NFL position, in roster order (offense, defense, special teams). */
export function listPositions(signal?: AbortSignal) {
  return get<NflPosition[]>('/positions', {}, signal)
}
