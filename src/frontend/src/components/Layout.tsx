import { NavLink, Outlet } from 'react-router'

const NAV_ITEMS = [
  { to: '/players', label: 'Player Lookup' },
  { to: '/leaderboard', label: 'Positional Leaderboard' },
]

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
      </aside>
      <main className="content">
        <Outlet />
      </main>
    </div>
  )
}
