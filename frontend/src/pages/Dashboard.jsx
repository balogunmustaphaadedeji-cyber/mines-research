import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import api from '../services/api'

export default function Dashboard() {
  const { user, health, refreshMe } = useAuth()
  const [perf, setPerf] = useState(null)
  const [recent, setRecent] = useState([])
  const [paying, setPaying] = useState(false)
  const [msg, setMsg] = useState('')

  const price = health?.price_per_round_naira ?? user?.price_per_round_naira ?? 100

  useEffect(() => {
    api.publicPerformance().then(setPerf).catch(() => {})
    api.myRounds().then((r) => setRecent((r.rounds || []).slice(0, 5))).catch(() => {})
    // Handle Paystack return
    const params = new URLSearchParams(window.location.search)
    const ref = params.get('reference') || params.get('trxref')
    if (ref) {
      api.verifyPayment(ref).then(async () => {
        setMsg('Payment verified. You have 1 prediction credit.')
        await refreshMe()
        window.history.replaceState({}, '', '/')
      }).catch(() => setMsg('Payment verification pending. Credits appear after Paystack confirms.'))
    }
  }, [refreshMe])

  const handlePay = async () => {
    setPaying(true)
    setMsg('')
    try {
      const callback = window.location.origin + '/'
      const res = await api.initPayment({ callback_url: callback, method: 'paystack' })
      if (res.authorization_url) {
        window.location.href = res.authorization_url
      } else {
        setMsg('Could not start payment. Try again.')
      }
    } catch (e) {
      setMsg(e.message || 'Payment failed')
    } finally {
      setPaying(false)
    }
  }

  return (
    <div>
      <div className="page-header">
        <h1>Welcome</h1>
        <p className="subtitle">
          Anonymous guest session · {user?.display_name || 'Guest'}
        </p>
      </div>

      {msg && <div className="alert alert-success">{msg}</div>}

      <div className="alert alert-info">
        Clearing browser data or switching devices may permanently lose access to this session and its history.
        History is retained for {health?.history_retention_hours ?? 48} hours.
      </div>

      <div className="stat-grid">
        <div className="stat-card">
          <div className="label">Free remaining</div>
          <div className="value green">{user?.free_predictions_remaining ?? 0}</div>
        </div>
        <div className="stat-card">
          <div className="label">Unused credits</div>
          <div className="value">{user?.unused_payment_credits ?? 0}</div>
        </div>
        <div className="stat-card">
          <div className="label">Price per prediction</div>
          <div className="value">₦{Number(price).toLocaleString()}</div>
        </div>
        <div className="stat-card">
          <div className="label">Reviewed (community)</div>
          <div className="value">{perf?.total_reviewed ?? '—'}</div>
        </div>
      </div>

      <div className="actions-row">
        <Link to="/predict" className="btn btn-primary btn-lg">Get Prediction</Link>
        <button className="btn btn-outline btn-lg" onClick={handlePay} disabled={paying}>
          {paying ? 'Starting…' : `Pay ₦${Number(price).toLocaleString()}`}
        </button>
      </div>

      <div className="card mt-2">
        <h2>Recent activity</h2>
        {recent.length === 0 ? (
          <p className="muted">No predictions yet. Start with your free prediction.</p>
        ) : (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Round</th>
                  <th>Time</th>
                  <th>Positions</th>
                  <th>Review</th>
                </tr>
              </thead>
              <tbody>
                {recent.map((r) => (
                  <tr key={r.round_id}>
                    <td style={{ fontFamily: 'monospace', fontSize: 12 }}>{r.round_id.slice(0, 8)}…</td>
                    <td>{r.created_at ? new Date(r.created_at).toLocaleString() : '—'}</td>
                    <td>{(r.predicted_positions || []).join(', ')}</td>
                    <td>{r.has_review ? <span className="badge badge-success">Done</span> : <span className="badge badge-warn">Pending</span>}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
        <div className="mt-1">
          <Link to="/rounds">View all rounds →</Link>
        </div>
      </div>

      {perf && (
        <div className="card mt-2">
          <h2>Community research summary</h2>
          <p className="muted mb-2">User-submitted outcomes — unverified. Not official accuracy.</p>
          <div className="stat-grid">
            {['4/4', '3/4', '2/4', '1/4', '0/4'].map((k) => (
              <div className="stat-card" key={k}>
                <div className="label">{k} safe</div>
                <div className="value">{perf.by_outcome?.[k] ?? 0}</div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}
