import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import api from '../services/api'

export default function Admin() {
  const { admin, adminLogout } = useAuth()
  const navigate = useNavigate()
  const [tab, setTab] = useState('overview')
  const [settings, setSettings] = useState(null)
  const [perf, setPerf] = useState(null)
  const [payments, setPayments] = useState([])
  const [guests, setGuests] = useState([])
  const [reviews, setReviews] = useState([])
  const [msg, setMsg] = useState('')
  const [form, setForm] = useState({})
  const [saving, setSaving] = useState(false)

  useEffect(() => {
    if (!admin) {
      navigate('/admin-login')
      return
    }
    loadAll()
  }, [admin, navigate])

  const loadAll = async () => {
    try {
      const [s, p, pay, u, r] = await Promise.all([
        api.adminSettings(),
        api.adminPerformance(),
        api.adminPayments(),
        api.adminUsers(),
        api.adminReviews({ limit: 30 }),
      ])
      setSettings(s.settings || s)
      setForm({
        price_per_round_naira: (s.settings || s).price_per_round_kobo
          ? (s.settings || s).price_per_round_kobo / 100
          : 100,
        free_predictions_per_account: (s.settings || s).free_predictions_per_account ?? 1,
        history_retention_hours: (s.settings || s).history_retention_hours ?? 48,
        payments_enabled: (s.settings || s).payments_enabled ?? false,
        prediction_enabled: (s.settings || s).prediction_enabled ?? true,
        maintenance_mode: (s.settings || s).maintenance_mode ?? false,
        announcement: (s.settings || s).announcement || '',
      })
      setPerf(p)
      setPayments(pay.payments || [])
      setGuests(u.guests || [])
      setReviews(r.reviews || [])
    } catch (e) {
      if (e.status === 401 || e.status === 403) {
        adminLogout()
        navigate('/admin-login')
      }
    }
  }

  const saveSettings = async () => {
    setSaving(true)
    setMsg('')
    try {
      await api.adminUpdateSettings(form)
      setMsg('Settings saved.')
      loadAll()
    } catch (e) {
      setMsg(e.message || 'Save failed')
    } finally {
      setSaving(false)
    }
  }

  if (!admin) return null

  const tabs = [
    { id: 'overview', label: 'Overview' },
    { id: 'settings', label: 'Settings' },
    { id: 'payments', label: 'Payments' },
    { id: 'guests', label: 'Guests' },
    { id: 'reviews', label: 'Reviews' },
  ]

  return (
    <div>
      <div className="page-header flex-between">
        <div>
          <h1>Admin Dashboard</h1>
          <p className="subtitle">Temporary admin session · expires in 2 hours</p>
        </div>
        <button className="btn btn-secondary btn-sm" onClick={() => { adminLogout(); navigate('/') }}>
          End session
        </button>
      </div>

      {msg && <div className="alert alert-success">{msg}</div>}

      <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap', marginBottom: 18 }}>
        {tabs.map((t) => (
          <button
            key={t.id}
            className={`btn btn-sm ${tab === t.id ? 'btn-primary' : 'btn-secondary'}`}
            onClick={() => setTab(t.id)}
          >
            {t.label}
          </button>
        ))}
      </div>

      {tab === 'overview' && perf && (
        <div>
          <div className="stat-grid">
            <div className="stat-card"><div className="label">Predictions</div><div className="value">{perf.total_predictions}</div></div>
            <div className="stat-card"><div className="label">Reviews</div><div className="value">{perf.total_reviews}</div></div>
            <div className="stat-card"><div className="label">Payments</div><div className="value">{perf.successful_payments}</div></div>
            <div className="stat-card"><div className="label">Guest sessions</div><div className="value">{perf.guest_sessions}</div></div>
          </div>
          <div className="card mt-2">
            <h2>Review outcomes (unverified)</h2>
            <div className="stat-grid">
              {Object.entries(perf.by_outcome || {}).map(([k, v]) => (
                <div className="stat-card" key={k}><div className="label">{k}</div><div className="value">{v}</div></div>
              ))}
            </div>
          </div>
        </div>
      )}

      {tab === 'settings' && (
        <div className="card">
          <h2>Pricing & system</h2>
          <div className="form-group">
            <label>Price per round (₦)</label>
            <input className="form-control" type="number" value={form.price_per_round_naira}
              onChange={(e) => setForm({ ...form, price_per_round_naira: parseFloat(e.target.value) || 0 })} />
          </div>
          <div className="form-group">
            <label>Free predictions per guest</label>
            <input className="form-control" type="number" value={form.free_predictions_per_account}
              onChange={(e) => setForm({ ...form, free_predictions_per_account: parseInt(e.target.value) || 0 })} />
          </div>
          <div className="form-group">
            <label>History retention (hours)</label>
            <input className="form-control" type="number" value={form.history_retention_hours}
              onChange={(e) => setForm({ ...form, history_retention_hours: parseInt(e.target.value) || 48 })} />
          </div>
          <div className="form-group">
            <label>
              <input type="checkbox" checked={!!form.payments_enabled}
                onChange={(e) => setForm({ ...form, payments_enabled: e.target.checked })} /> Payments enabled
            </label>
          </div>
          <div className="form-group">
            <label>
              <input type="checkbox" checked={!!form.prediction_enabled}
                onChange={(e) => setForm({ ...form, prediction_enabled: e.target.checked })} /> Predictions enabled
            </label>
          </div>
          <div className="form-group">
            <label>
              <input type="checkbox" checked={!!form.maintenance_mode}
                onChange={(e) => setForm({ ...form, maintenance_mode: e.target.checked })} /> Maintenance mode
            </label>
          </div>
          <div className="form-group">
            <label>Announcement</label>
            <textarea className="form-control" value={form.announcement}
              onChange={(e) => setForm({ ...form, announcement: e.target.value })} />
          </div>
          <button className="btn btn-primary" onClick={saveSettings} disabled={saving}>
            {saving ? 'Saving…' : 'Save settings'}
          </button>
          <p className="muted mt-2">ADMIN_CODE is never shown here and is not stored in the database.</p>
        </div>
      )}

      {tab === 'payments' && (
        <div className="card">
          <h2>Recent payments</h2>
          <p className="muted mb-2">Paystack webhook / verify only. No manual bank confirmation.</p>
          <div className="table-wrap">
            <table>
              <thead>
                <tr><th>Ref</th><th>User</th><th>Amount</th><th>Status</th><th>Consumed</th><th>Date</th></tr>
              </thead>
              <tbody>
                {payments.map((p) => (
                  <tr key={p.id}>
                    <td style={{ fontFamily: 'monospace', fontSize: 11 }}>{p.reference?.slice(0, 18)}</td>
                    <td>{p.user_id || '—'}</td>
                    <td>₦{p.amount_naira}</td>
                    <td><span className={`badge ${p.status === 'success' ? 'badge-success' : 'badge-warn'}`}>{p.status}</span></td>
                    <td>{p.consumed ? 'Yes' : 'No'}</td>
                    <td>{p.created_at ? new Date(p.created_at).toLocaleString() : ''}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {tab === 'guests' && (
        <div className="card">
          <h2>Guest sessions</h2>
          <div className="table-wrap">
            <table>
              <thead>
                <tr><th>ID</th><th>Name</th><th>Free used</th><th>Created</th><th>Last seen</th></tr>
              </thead>
              <tbody>
                {guests.map((g) => (
                  <tr key={g.id}>
                    <td>{g.id}</td>
                    <td>{g.display_name}</td>
                    <td>{g.free_used}</td>
                    <td>{g.created_at ? new Date(g.created_at).toLocaleString() : ''}</td>
                    <td>{g.last_seen ? new Date(g.last_seen).toLocaleString() : '—'}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {tab === 'reviews' && (
        <div className="card">
          <h2>Customer reviews</h2>
          <div className="table-wrap">
            <table>
              <thead>
                <tr><th>Round</th><th>Outcome</th><th>Stake</th><th>Comments</th><th>Date</th></tr>
              </thead>
              <tbody>
                {reviews.map((r) => (
                  <tr key={r.id}>
                    <td style={{ fontFamily: 'monospace', fontSize: 11 }}>{r.round_id?.slice(0, 10)}</td>
                    <td>{r.outcome_label}</td>
                    <td>{r.stake_amount_naira ?? '—'}</td>
                    <td>{r.comments?.slice(0, 40) || '—'}</td>
                    <td>{r.created_at ? new Date(r.created_at).toLocaleString() : ''}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  )
}
