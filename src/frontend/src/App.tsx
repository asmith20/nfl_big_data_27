import { Navigate, Route, Routes } from 'react-router'

import Layout from './components/Layout'
import PlayerLookup from './pages/PlayerLookup'
import PositionalLeaderboard from './pages/PositionalLeaderboard'

export default function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route index element={<Navigate to="/players" replace />} />
        <Route path="players" element={<PlayerLookup />} />
        <Route path="players/:nflId" element={<PlayerLookup />} />
        <Route path="leaderboard" element={<PositionalLeaderboard />} />
        {/* Old URL of the page this replaced. */}
        <Route path="positions" element={<Navigate to="/leaderboard" replace />} />
        <Route path="*" element={<Navigate to="/players" replace />} />
      </Route>
    </Routes>
  )
}
