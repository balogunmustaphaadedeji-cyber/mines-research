import { useEffect, useState } from 'react'
import api from '../services/api'

export default function Performance() {
  const [data, setData] = useState(null)
  const [err, setErr] = useState('')

  useEffect(() => {
    api.publicPerformance()
      .then(setData)
      .catch((e) => setErr(e.message))
  }, [])

  if (err) return <div className="alert alert-danger">{err}</div>
  if (!data) return <div>Loading performance…</div>

  return (
    <div>
      <h1 className="page-title">Performance</h1>
      <div className="alert alert-warning">
        Metrics are computed only from user-submitted reviews. Sample sizes may be small.
        Do not treat these as proof of a verified winning algorithm.
      </div>

      <div className="card">
        <h2>Sample</h2>
        <p>Total reviews: <strong>{data.sample_size}</strong></p>
        <p>Scored (0–4 safe): <strong>{data.scored_sample_size}</strong></p>
        {data.overall_safe_tile_rate != null && (
          <p>Overall safe-tile rate: <strong>{(data.overall_safe_tile_rate * 100).toFixed(1)}%</strong></p>
        )}
        <p style={{ fontSize: 13, opacity: 0.75 }}>
          Random baseline (approx. probability of 4/4 by pure chance):{' '}
          <strong>{(data.random_baseline_4of4 * 100).toFixed(4)}%</strong>
        </p>
      </div>

      <div className="card">
        <h2>Outcome distribution</h2>
        <div className="stats-row">
          {Object.entries(data.outcome_counts || {}).map(([k, v]) => (
            <div key={k} className="stat-chip">
              <span className="stat-val">{v}</span>
              <span className="stat-lbl">{k}</span>
            </div>
          ))}
        </div>
      </div>

      <p style={{ fontSize: 12, opacity: 0.7, marginTop: 16 }}>{data.disclaimer}</p>
    </div>
  )
}
