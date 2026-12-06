import { useState } from 'react'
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
  { to: '/', label: 'Dashboard', ico: '⌂', end: true },
  { to: '/predict', label: 'Prediction', ico: '◈' },
  { to: '/rounds', label: 'My Rounds', ico: '☰' },
  { to: '/performance', label: 'Performance', ico: '%' },
  { to: '/account', label: 'Account', ico: '☺' },
]

function NavItems({ onNavigate }) {
  const { admin } = useAuth()
  return (
    <>
      {customerNav.map((n) => (
        <NavLink
          key={n.to}
          to={n.to}
          end={n.end}
          className={({ isActive }) => (isActive ? 'active' : '')}
          onClick={onNavigate}
        >
          <span>{n.ico}</span> {n.label}
        </NavLink>
      ))}
      {admin && (
        <NavLink to="/admin" className={({ isActive }) => (isActive ? 'active' : '')} onClick={onNavigate}>
          <span>⚙</span> Admin
        </NavLink>
      )}
    </>
  )
}

function Shell({ children }) {
  const { user, admin, logout, adminLogout, health } = useAuth()
  const [menuOpen, setMenuOpen] = useState(false)

  const price = health?.price_per_round_naira ?? 100

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="logo">MINES RESEARCH</div>
        <div className="logo-sub">Experimental · Not a guarantee</div>
        <nav><NavItems /></nav>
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

      <div className="mobile-header">
        <div className="logo">MINES RESEARCH</div>
        <button className="menu-btn" onClick={() => setMenuOpen(true)} aria-label="Menu">☰</button>
      </div>
      <div className={`mobile-nav-overlay ${menuOpen ? 'open' : ''}`} onClick={() => setMenuOpen(false)} />
      <div className={`mobile-drawer ${menuOpen ? 'open' : ''}`}>
        <div className="logo">MINES RESEARCH</div>
        <div className="logo-sub">Experimental · Not a guarantee</div>
        <nav style={{ flex: 1, display: 'flex', flexDirection: 'column', gap: 2, padding: '0 10px' }}>
          <NavItems onNavigate={() => setMenuOpen(false)} />
        </nav>
        <div className="side-footer">
          {admin ? (
            <button className="btn btn-sm btn-secondary btn-block" onClick={() => { adminLogout(); setMenuOpen(false) }}>End admin</button>
          ) : (
            <div className="guest-label">{user?.display_name || 'Guest'}</div>
          )}
        </div>
      </div>

      <main className="main">
        {health?.announcement && (
          <div className="alert alert-info">{health.announcement}</div>
        )}
        {health?.maintenance_mode && (
          <div className="alert alert-warning">System is under maintenance. Some features may be unavailable.</div>
        )}
        {children}
      </main>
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
