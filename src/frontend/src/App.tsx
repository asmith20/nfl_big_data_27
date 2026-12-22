import { Navigate, Route, Routes } from 'react-router'

import Layout from './components/Layout'
import PlayerLookup from './pages/PlayerLookup'
import PositionStats from './pages/PositionStats'

export default function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route index element={<Navigate to="/players" replace />} />
        <Route path="players" element={<PlayerLookup />} />
        <Route path="players/:nflId" element={<PlayerLookup />} />
        <Route path="positions" element={<PositionStats />} />
        <Route path="*" element={<Navigate to="/players" replace />} />
      </Route>
    </Routes>
  )
}
