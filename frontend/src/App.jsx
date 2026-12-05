import { Routes, Route, NavLink } from 'react-router-dom'
import Dashboard from './pages/Dashboard'
import Research from './pages/Research'
import History from './pages/History'
import Algorithms from './pages/Algorithms'
import Settings from './pages/Settings'

const nav = [
  { to: '/', label: 'Dashboard', end: true },
  { to: '/research', label: 'Run Research' },
  { to: '/algorithms', label: 'Algorithms' },
  { to: '/history', label: 'History' },
  { to: '/settings', label: 'Settings' },
]

export default function App() {
  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="logo">MINES RESEARCH</div>
        <nav>
          {nav.map((n) => (
            <NavLink key={n.to} to={n.to} end={n.end} className={({ isActive }) => (isActive ? 'active' : '')}>
              {n.label}
            </NavLink>
          ))}
        </nav>
      </aside>
      <main className="main">
        <Routes>
          <Route path="/" element={<Dashboard />} />
          <Route path="/research" element={<Research />} />
          <Route path="/algorithms" element={<Algorithms />} />
          <Route path="/history" element={<History />} />
          <Route path="/settings" element={<Settings />} />
        </Routes>
      </main>
    </div>
  )
}
