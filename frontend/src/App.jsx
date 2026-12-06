import { Routes, Route, NavLink, Navigate } from 'react-router-dom'
import { useAuth } from './context/AuthContext'
import Dashboard from './pages/Dashboard'
import Predict from './pages/Predict'
import MyRounds from './pages/MyRounds'
import Performance from './pages/Performance'
import Account from './pages/Account'
import Admin from './pages/Admin'
import AdminLogin from './pages/AdminLogin'

const customerNav = [
  { to: '/', label: 'Home', ico: '⌂', end: true },
  { to: '/predict', label: 'Predict', ico: '◈' },
  { to: '/rounds', label: 'Rounds', ico: '☰' },
  { to: '/performance', label: 'Stats', ico: '%' },
  { to: '/account', label: 'Account', ico: '☺' },
]

function SideNavItems() {
  const { admin } = useAuth()
  return (
    <>
      {customerNav.map((n) => (
        <NavLink
          key={n.to}
          to={n.to}
          end={n.end}
          className={({ isActive }) => (isActive ? 'active' : '')}
        >
          <span>{n.ico}</span> {n.label === 'Home' ? 'Dashboard' : n.label === 'Predict' ? 'Prediction' : n.label === 'Rounds' ? 'My Rounds' : n.label === 'Stats' ? 'Performance' : n.label}
        </NavLink>
      ))}
      {admin && (
        <NavLink to="/admin" className={({ isActive }) => (isActive ? 'active' : '')}>
          <span>⚙</span> Admin
        </NavLink>
      )}
    </>
  )
}

function BottomNav() {
  const { admin } = useAuth()
  return (
    <nav className="bottom-nav" aria-label="Main">
      {customerNav.map((n) => (
        <NavLink
          key={n.to}
          to={n.to}
          end={n.end}
          className={({ isActive }) => (isActive ? 'active' : '')}
        >
          <span className="bn-ico">{n.ico}</span>
          <span className="bn-label">{n.label}</span>
        </NavLink>
      ))}
      {admin && (
        <NavLink to="/admin" className={({ isActive }) => (isActive ? 'active' : '')}>
          <span className="bn-ico">⚙</span>
          <span className="bn-label">Admin</span>
        </NavLink>
      )}
    </nav>
  )
}

function Shell({ children }) {
  const { user, admin, adminLogout, health } = useAuth()
  const price = health?.price_per_round_naira ?? 100

  return (
    <div className="app-shell">
      {/* Desktop sidebar */}
      <aside className="sidebar">
        <div className="logo">MINES RESEARCH</div>
        <div className="logo-sub">Experimental · Not a guarantee</div>
        <nav><SideNavItems /></nav>
        <div className="side-footer">
          {admin ? (
            <>
              <div className="guest-label">Admin session</div>
              <span className="badge badge-warn">ADMIN</span>
              <button className="btn btn-sm btn-secondary" style={{ marginTop: 8, width: '100%' }} onClick={adminLogout}>
                End admin session
              </button>
            </>
          ) : (
            <>
              <div className="guest-label">{user?.display_name || 'Guest'}</div>
              <span className={`badge ${user?.free_predictions_remaining > 0 || user?.unused_payment_credits > 0 ? 'badge-free' : 'badge-paid'}`}>
                {user?.free_predictions_remaining > 0
                  ? `${user.free_predictions_remaining} FREE LEFT`
                  : user?.unused_payment_credits > 0
                    ? `${user.unused_payment_credits} CREDIT(S)`
                    : 'PAY PER ROUND'}
              </span>
              <div style={{ fontSize: 11, marginTop: 6 }}>₦{Number(price).toLocaleString()}/prediction</div>
              <NavLink to="/admin-login" style={{ display: 'block', marginTop: 10, fontSize: 11, color: 'var(--text-secondary)' }}>
                Admin access
              </NavLink>
            </>
          )}
        </div>
      </aside>

      {/* Mobile top bar (compact, no hamburger) */}
      <header className="mobile-header">
        <div className="logo">MINES RESEARCH</div>
        <div className="mobile-header-meta">
          {admin ? (
            <span className="badge badge-warn">ADMIN</span>
          ) : (
            <span className={`badge ${user?.free_predictions_remaining > 0 || user?.unused_payment_credits > 0 ? 'badge-free' : 'badge-paid'}`}>
              {user?.free_predictions_remaining > 0
                ? `${user.free_predictions_remaining} FREE`
                : user?.unused_payment_credits > 0
                  ? `${user.unused_payment_credits} CREDIT`
                  : 'PAY'}
            </span>
          )}
        </div>
      </header>

      <main className="main">
        {health?.announcement && (
          <div className="alert alert-info">{health.announcement}</div>
        )}
        {health?.maintenance_mode && (
          <div className="alert alert-warning">System is under maintenance. Some features may be unavailable.</div>
        )}
        {children}
      </main>

      {/* Mobile bottom navigation */}
      <BottomNav />
    </div>
  )
}

function RequireAuth({ children }) {
  const { user, admin, loading } = useAuth()
  if (loading) return <div className="loading-center"><div className="spinner" /><div>Loading…</div></div>
  if (admin) return children
  if (!user) return <div className="loading-center"><div className="spinner" /><div>Starting session…</div></div>
  return children
}

export default function App() {
  return (
    <Routes>
      <Route path="/admin-login" element={<AdminLogin />} />
      <Route path="/*" element={
        <RequireAuth>
          <Shell>
            <Routes>
              <Route path="/" element={<Dashboard />} />
              <Route path="/predict" element={<Predict />} />
              <Route path="/rounds" element={<MyRounds />} />
              <Route path="/performance" element={<Performance />} />
              <Route path="/account" element={<Account />} />
              <Route path="/admin" element={<Admin />} />
              <Route path="*" element={<Navigate to="/" replace />} />
            </Routes>
          </Shell>
        </RequireAuth>
      } />
    </Routes>
  )
}
