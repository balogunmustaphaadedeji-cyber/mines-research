import { useEffect, useState } from 'react'
import api from '../services/api'

export default function Performance() {
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    api.publicPerformance()
      .then(setData)
      .catch(() => setData(null))
      .finally(() => setLoading(false))
  }, [])

  if (loading) return <div className="loading-center"><div className="spinner" /><div>Loading…</div></div>

  const by = data?.by_outcome || {}
  const total = data?.total_reviewed || 0
  const baseline = data?.random_baseline

  return (
    <div>
      <div className="page-header">
        <h1>Performance</h1>
        <p className="subtitle">Community-submitted review outcomes</p>
      </div>

      <div className="alert alert-warning">
        All figures below are user-submitted and <strong>unverified</strong>. They are not official accuracy metrics and must not be treated as a success rate guarantee.
      </div>

      <div className="stat-grid">
        <div className="stat-card">
          <div className="label">Total reviewed</div>
          <div className="value">{total}</div>
        </div>
        {['4/4', '3/4', '2/4', '1/4', '0/4'].map((k) => (
          <div className="stat-card" key={k}>
            <div className="label">{k} safe</div>
            <div className="value">{by[k] ?? 0}</div>
          </div>
        ))}
      </div>

      <div className="card mt-2">
        <h2>Random baseline comparison</h2>
        <p className="muted">
          Probability of randomly selecting 4 safe tiles on a 5×5 board with 3 mines.
        </p>
        {baseline && typeof baseline === 'object' ? (
          <p>
            Approx. P(all 4 safe) ≈{' '}
            <strong>
              {typeof baseline.prob_all_four_safe_random === 'number'
                ? (baseline.prob_all_four_safe_random * 100).toFixed(2) + '%'
                : JSON.stringify(baseline)}
            </strong>
          </p>
        ) : (
          <p className="muted">Baseline data unavailable.</p>
        )}
      </div>

      <div className="card mt-2">
        <h2>Notes</h2>
        <ul className="muted" style={{ paddingLeft: 18 }}>
          <li>Reviews are optional and self-reported.</li>
          <li>Abandoned / unknown outcomes are tracked separately.</li>
          <li>No fabricated percentages are shown.</li>
        </ul>
      </div>
    </div>
  )
}
