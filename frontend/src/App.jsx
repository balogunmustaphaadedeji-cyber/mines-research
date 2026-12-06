import { Routes, Route, NavLink, Navigate } from 'react-router-dom'
import { useAuth } from './context/AuthContext'
import Dashboard from './pages/Dashboard'
import Predict from './pages/Predict'
import MyRounds from './pages/MyRounds'
import Performance from './pages/Performance'
import Account from './pages/Account'
import Admin from './pages/Admin'
import Login from './pages/Login'

const customerNav = [
  { to: '/', label: 'Dashboard', ico: '⌂', end: true },
  { to: '/predict', label: 'Prediction', ico: '◈' },
  { to: '/rounds', label: 'My Rounds', ico: '☰' },
  { to: '/performance', label: 'Performance', ico: '%' },
  { to: '/account', label: 'Account', ico: '☺' },
]

function Shell({ children }) {
  const { user, logout, health } = useAuth()
  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="logo">MINES RESEARCH</div>
        <div className="logo-sub">Experimental · Not a guarantee</div>
        <nav>
          {customerNav.map((n) => (
            <NavLink key={n.to} to={n.to} end={n.end} className={({ isActive }) => (isActive ? 'active' : '')}>
              <span>{n.ico}</span> {n.label}
            </NavLink>
          ))}
          {user?.is_admin && (
            <NavLink to="/admin" className={({ isActive }) => (isActive ? 'active' : '')}>
              <span>⚙</span> Admin
            </NavLink>
          )}
        </nav>
        <div className="side-footer">
          <div style={{ marginBottom: 6, fontSize: 12, opacity: 0.8 }}>{user?.email}</div>
          <span className={`badge ${user?.free_predictions_remaining > 0 || user?.unused_payment_credits > 0 ? 'badge-free' : 'badge-paid'}`}>
            {user?.free_predictions_remaining > 0
              ? `${user.free_predictions_remaining} FREE LEFT`
              : user?.unused_payment_credits > 0
                ? `${user.unused_payment_credits} CREDIT(S)`
                : 'PAY PER ROUND'}
          </span>
          {health?.price_per_round_naira != null && (
            <div style={{ fontSize: 11, marginTop: 6, opacity: 0.7 }}>
              ₦{Number(health.price_per_round_naira).toLocaleString()}/prediction
            </div>
          )}
          {user?.subscription_active && user?.subscription_expires_at && (
            <div style={{ fontSize: 11, marginTop: 4, opacity: 0.7 }}>
              Until {new Date(user.subscription_expires_at).toLocaleString()}
            </div>
          )}
          <button className="btn btn-sm" style={{ marginTop: 8, width: '100%' }} onClick={logout}>
            Log out
          </button>
        </div>
      </aside>
      <main className="main">
        {health?.announcement && (
          <div className="alert alert-info" style={{ marginBottom: 12 }}>{health.announcement}</div>
        )}
        {health?.maintenance_mode && (
          <div className="alert alert-danger">System is in maintenance mode.</div>
        )}
        {children}
      </main>
      <nav className="bottom-nav">
        {customerNav.map((n) => (
          <NavLink key={n.to} to={n.to} end={n.end} className={({ isActive }) => (isActive ? 'active' : '')}>
            <span className="ico">{n.ico}</span>
            <span className="lbl">{n.label}</span>
          </NavLink>
        ))}
      </nav>
    </div>
  )
}

function Private({ children }) {
  const { user, loading } = useAuth()
  if (loading) return <div className="loading-screen">Loading…</div>
  if (!user) return <Navigate to="/login" replace />
  return <Shell>{children}</Shell>
}

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<Login />} />
      <Route path="/" element={<Private><Dashboard /></Private>} />
      <Route path="/predict" element={<Private><Predict /></Private>} />
      <Route path="/rounds" element={<Private><MyRounds /></Private>} />
      <Route path="/performance" element={<Private><Performance /></Private>} />
      <Route path="/account" element={<Private><Account /></Private>} />
      <Route path="/admin" element={<Private><Admin /></Private>} />
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  )
}
