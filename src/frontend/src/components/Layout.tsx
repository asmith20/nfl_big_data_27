import { NavLink, Outlet } from 'react-router'

const NAV_ITEMS = [
  { to: '/players', label: 'Player Lookup' },
  { to: '/leaderboard', label: 'Positional Leaderboard' },
]

// MLflow serves its own UI on another port (the `mlflow` Compose service). Use the host the app
// was loaded from, so the link also works when the app is opened from another machine.
const MLFLOW_PORT = import.meta.env.VITE_MLFLOW_PORT || '5000'
const mlflowUrl = `${window.location.protocol}//${window.location.hostname}:${MLFLOW_PORT}`

export default function Layout() {
  return (
    <div className="app">
      <aside className="sidebar">
        <div className="sidebar-title">NFL Big Data 2027</div>
        <nav className="sidebar-nav">
          {NAV_ITEMS.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              className={({ isActive }) => (isActive ? 'nav-link active' : 'nav-link')}
            >
              {item.label}
            </NavLink>
          ))}
        </nav>
        <nav className="sidebar-nav sidebar-external">
          <a className="nav-link" href={mlflowUrl} target="_blank" rel="noreferrer">
            MLflow <span aria-hidden="true">↗</span>
            <span className="visually-hidden"> (opens in a new tab)</span>
          </a>
        </nav>
      </aside>
      <main className="content">
        <Outlet />
      </main>
    </div>
  )
}
