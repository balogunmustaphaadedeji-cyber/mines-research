import { useEffect, useState } from 'react'
import { useAuth } from '../context/AuthContext'
import api from '../services/api'

export default function Admin() {
  const { user } = useAuth()
  const [tab, setTab] = useState('stats')
  const [stats, setStats] = useState(null)
  const [settings, setSettings] = useState(null)
  const [reviews, setReviews] = useState([])
  const [pending, setPending] = useState([])
  const [perf, setPerf] = useState(null)
  const [msg, setMsg] = useState('')
  const [err, setErr] = useState('')

  const load = async () => {
    try {
      if (tab === 'stats') setStats(await api.adminReviewStats())
      if (tab === 'settings') setSettings(await api.adminSettings())
      if (tab === 'reviews') {
        const d = await api.adminReviews({ limit: 50 })
        setReviews(d.reviews || [])
      }
      if (tab === 'payments') setPending((await api.adminPendingPayments()).payments || [])
      if (tab === 'performance') setPerf(await api.adminPerformance())
    } catch (e) {
      setErr(e.message)
    }
  }

  useEffect(() => {
    if (!user?.is_admin) return
    load()
  }, [tab, user])

  if (!user?.is_admin) {
    return <div className="alert alert-danger">Admin only</div>
  }

  const saveSettings = async () => {
    setErr('')
    setMsg('')
    try {
      const body = {
        price_per_round_naira: parseFloat(settings.price_per_round_naira),
        history_retention_hours: parseInt(settings.history_retention_hours, 10),
        free_predictions_per_account: parseInt(settings.free_predictions_per_account, 10),
        daily_prediction_limit: parseInt(settings.daily_prediction_limit, 10),
        history_retention_hours: parseInt(settings.history_retention_hours, 10),
        payments_enabled: !!settings.payments_enabled,
        prediction_enabled: !!settings.prediction_enabled,
        maintenance_mode: !!settings.maintenance_mode,
        announcement: settings.announcement || '',
        bank_transfer_instructions: settings.bank_transfer_instructions || '',
        active_algorithm_version: settings.active_algorithm_version,
      }
      const updated = await api.adminUpdateSettings(body)
      setSettings(updated)
      setMsg('Settings saved.')
    } catch (e) {
      setErr(e.message)
    }
  }

  const confirmPay = async (id) => {
    await api.adminConfirmPayment(id)
    setMsg('Payment confirmed.')
    load()
  }
  const rejectPay = async (id) => {
    await api.adminRejectPayment(id)
    setMsg('Payment rejected.')
    load()
  }
  const runCleanup = async () => {
    const r = await api.adminCleanup()
    setMsg(`Cleanup: ${r.deleted_predictions} predictions, ${r.deleted_reviews} reviews deleted.`)
  }

  return (
    <div>
      <h1 className="page-title">Admin</h1>
      <div className="tabs">
        {['stats', 'reviews', 'payments', 'settings', 'performance'].map((t) => (
          <button key={t} className={`btn btn-sm ${tab === t ? 'btn-primary' : ''}`} onClick={() => setTab(t)}>
            {t}
          </button>
        ))}
      </div>
      {msg && <div className="alert alert-success">{msg}</div>}
      {err && <div className="alert alert-danger">{err}</div>}

      {tab === 'stats' && stats && (
        <div className="card">
          <h2>Review centre overview</h2>
          <div className="stats-row">
            <div className="stat-chip"><span className="stat-val">{stats.total_predictions}</span><span className="stat-lbl">Predictions</span></div>
            <div className="stat-chip"><span className="stat-val">{stats.total_paid_predictions}</span><span className="stat-lbl">Paid</span></div>
            <div className="stat-chip"><span className="stat-val">{stats.total_free_predictions}</span><span className="stat-lbl">Free</span></div>
            <div className="stat-chip"><span className="stat-val">{stats.total_submitted_reviews}</span><span className="stat-lbl">Reviews</span></div>
            <div className="stat-chip"><span className="stat-val">{stats.reviews_awaiting_verification}</span><span className="stat-lbl">Awaiting</span></div>
          </div>
          <h3 style={{ marginTop: 16 }}>Outcomes</h3>
          <div className="stats-row">
            {Object.entries(stats.outcomes || {}).map(([k, v]) => (
              <div key={k} className="stat-chip"><span className="stat-val">{v}</span><span className="stat-lbl">{k}</span></div>
            ))}
          </div>
          <p style={{ marginTop: 12 }}>User-reported stakes total: ₦{stats.user_reported_stake_total_naira}</p>
          <button className="btn btn-sm" style={{ marginTop: 12 }} onClick={runCleanup}>Run 48h cleanup now</button>
        </div>
      )}

      {tab === 'reviews' && (
        <div className="card">
          <h2>Recent reviews</h2>
          {reviews.map((r) => (
            <div key={r.id} style={{ borderBottom: '1px solid var(--border)', padding: '10px 0', fontSize: 14 }}>
              <strong>{r.outcome_label}</strong> · user {r.user_id} · round {r.round_id?.slice(0, 8)}…
              {r.stake_amount_naira != null && ` · stake ₦${r.stake_amount_naira}`}
              {r.financial_outcome && r.financial_outcome !== 'not_reported' && ` · fin: ${r.financial_outcome}`}
              <div style={{ opacity: 0.7 }}>{r.comments}</div>
              <div style={{ marginTop: 4 }}>
                {!r.admin_verified && (
                  <button className="btn btn-sm" onClick={async () => { await api.adminUpdateReview(r.id, { admin_verified: true }); load() }}>
                    Mark verified
                  </button>
                )}
                {!r.admin_flagged && (
                  <button className="btn btn-sm" style={{ marginLeft: 6 }} onClick={async () => { await api.adminUpdateReview(r.id, { admin_flagged: true }); load() }}>
                    Flag
                  </button>
                )}
              </div>
            </div>
          ))}
        </div>
      )}

      {tab === 'payments' && (
        <div className="card">
          <h2>Pending bank transfers</h2>
          {pending.length === 0 && <p>No pending bank transfers.</p>}
          {pending.map((p) => (
            <div key={p.id} style={{ borderBottom: '1px solid var(--border)', padding: '10px 0' }}>
              <code>{p.reference}</code> · user {p.user_id} · ₦{p.amount_naira}
              <div>Bank ref: {p.bank_reference}</div>
              <button className="btn btn-sm btn-primary" onClick={() => confirmPay(p.id)}>Confirm</button>
              <button className="btn btn-sm" style={{ marginLeft: 6 }} onClick={() => rejectPay(p.id)}>Reject</button>
            </div>
          ))}
        </div>
      )}

      {tab === 'settings' && settings && (
        <div className="card">
          <h2>Admin settings</h2>
          <label>Price per prediction (₦)</label>
          <input type="number" value={settings.price_per_round_naira ?? 100}
            onChange={(e) => setSettings({ ...settings, price_per_round_naira: e.target.value })}
            style={{ width: '100%', padding: 8, marginBottom: 10 }} />

          <label>Free predictions per account</label>
          <input type="number" value={settings.free_predictions_per_account ?? 1}
            onChange={(e) => setSettings({ ...settings, free_predictions_per_account: e.target.value })}
            style={{ width: '100%', padding: 8, marginBottom: 10 }} />

          <label>History retention (hours)</label>
          <input type="number" value={settings.history_retention_hours ?? 48}
            onChange={(e) => setSettings({ ...settings, history_retention_hours: e.target.value })}
            style={{ width: '100%', padding: 8, marginBottom: 10 }} />
          <label>
            <input type="checkbox" checked={!!settings.payments_enabled}
              onChange={(e) => setSettings({ ...settings, payments_enabled: e.target.checked })} /> Payments enabled
          </label>
          <br />
          <label>
            <input type="checkbox" checked={!!settings.prediction_enabled}
              onChange={(e) => setSettings({ ...settings, prediction_enabled: e.target.checked })} /> Prediction enabled
          </label>
          <br />
          <label>
            <input type="checkbox" checked={!!settings.maintenance_mode}
              onChange={(e) => setSettings({ ...settings, maintenance_mode: e.target.checked })} /> Maintenance mode
          </label>
          <br />
          <label>Announcement</label>
          <input value={settings.announcement || ''}
            onChange={(e) => setSettings({ ...settings, announcement: e.target.value })}
            style={{ width: '100%', padding: 8, marginBottom: 10 }} />
          <label>Bank transfer instructions</label>
          <textarea value={settings.bank_transfer_instructions || ''}
            onChange={(e) => setSettings({ ...settings, bank_transfer_instructions: e.target.value })}
            rows={4} style={{ width: '100%', padding: 8, marginBottom: 10 }} />
          <label>Active algorithm version</label>
          <input value={settings.active_algorithm_version || 'exhaustive-v1'}
            onChange={(e) => setSettings({ ...settings, active_algorithm_version: e.target.value })}
            style={{ width: '100%', padding: 8, marginBottom: 10 }} />
          <button className="btn btn-primary" onClick={saveSettings}>Save settings</button>
        </div>
      )}

      {tab === 'performance' && perf && (
        <div className="card">
          <h2>Algorithm performance</h2>
          <p>Sample size: {perf.sample_size} (scored: {perf.scored_sample_size})</p>
          {perf.overall_safe_tile_rate != null && (
            <p>Safe-tile rate: {(perf.overall_safe_tile_rate * 100).toFixed(2)}%</p>
          )}
          <p>Random baseline 4/4: {(perf.random_baseline_4of4 * 100).toFixed(4)}%</p>
          <div className="stats-row">
            {Object.entries(perf.outcome_counts || {}).map(([k, v]) => (
              <div key={k} className="stat-chip"><span className="stat-val">{v}</span><span className="stat-lbl">{k}</span></div>
            ))}
          </div>
          <p style={{ fontSize: 12, marginTop: 12, opacity: 0.75 }}>{perf.note}</p>
        </div>
      )}
    </div>
  )
}
