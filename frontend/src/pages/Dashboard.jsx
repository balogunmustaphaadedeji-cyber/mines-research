import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import api from '../services/api'

export default function Dashboard() {
  const { user, health, refresh } = useAuth()
  const [cfg, setCfg] = useState(null)
  const [perf, setPerf] = useState(null)
  useEffect(() => {
    api.predictConfig().then(setCfg).catch(() => {})
    api.publicPerformance().then(setPerf).catch(() => {})
    refresh()
  }, [refresh])
  const price = health?.price_per_round_naira ?? cfg?.price_per_round_naira ?? 100
  const freeLeft = user?.free_predictions_remaining ?? 0
  const credits = user?.unused_payment_credits ?? 0

  return (
    <div>
      <h1 className="page-title">Dashboard</h1>
      <div className="alert alert-warning">
        Research-based prediction suggestions only. <strong>Not guaranteed</strong>. You may win or lose.
        The platform does not control outcomes and never holds your stakes.
      </div>
      <div className="grid-2">
        <div className="card">
          <h2>Your access</h2>
          <p>Free predictions left: <strong>{freeLeft}</strong></p>
          <p>Unused payment credits: <strong>{credits}</strong></p>
          <p>Price per prediction: <strong>₦{Number(price).toLocaleString()}</strong></p>
          <div style={{ marginTop: 16, display: 'flex', gap: 8, flexWrap: 'wrap' }}>
            <Link to="/predict" className="btn btn-primary">Get prediction</Link>
            <Link to="/account" className="btn">Pay ₦{Number(price).toLocaleString()}</Link>
          </div>
        </div>
        <div className="card">
          <h2>How it works</h2>
          <ol style={{ paddingLeft: 18, lineHeight: 1.7, fontSize: 14 }}>
            <li>One free prediction if eligible.</li>
            <li>Each extra prediction costs ₦{Number(price).toLocaleString()}.</li>
            <li>Paystack confirms payment on the server.</li>
            <li>One payment = one prediction credit.</li>
            <li>Play independently; optionally submit a review.</li>
          </ol>
        </div>
      </div>
      <div className="card" style={{ marginTop: 16 }}>
        <h2>History retention</h2>
        <p>Prediction details are kept for <strong>{cfg?.history_retention_hours ?? 48} hours</strong>, then deleted. Payments are preserved.</p>
      </div>
      {perf && (
        <div className="card" style={{ marginTop: 16 }}>
          <h2>Community review sample</h2>
          <p style={{ fontSize: 13, opacity: 0.8 }}>User-submitted only. Sample: {perf.sample_size}</p>
          <div className="stats-row">
            {Object.entries(perf.outcome_counts || {}).map(([k, v]) => (
              <div key={k} className="stat-chip"><span className="stat-val">{v}</span><span className="stat-lbl">{k}</span></div>
            ))}
          </div>
          <Link to="/performance" className="btn btn-sm" style={{ marginTop: 8 }}>Performance</Link>
        </div>
      )}
    </div>
  )
}
