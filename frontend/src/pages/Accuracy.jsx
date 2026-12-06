import { useEffect, useState } from 'react'
import { api } from '../services/api'

export default function Accuracy() {
  const [data, setData] = useState(null)
  const [pred, setPred] = useState(null)
  const [error, setError] = useState(null)
  useEffect(() => {
    api.accuracy().then(setData).catch((e) => setError(e.message))
    api.predictAccuracy().then(setPred).catch(() => {})
  }, [])

  return (
    <div>
      <h1 className="page-title">Accuracy & Testing</h1>
      <div className="alert alert-warning">
        Metrics use only recorded outcomes. No invented percentages. Compare prediction rates to the random baseline.
      </div>
      {error && <div className="alert alert-danger">{error}</div>}

      <div className="card">
        <h2>Next-game prediction (4 candidates)</h2>
        {pred ? (
          pred.sample_size === 0 ? (
            <p className="text-muted">{pred.message}</p>
          ) : (
            <div className="stats-grid">
              <div className="stat"><div className="val">{pred.sample_size}</div><div className="lbl">Evaluated</div></div>
              <div className="stat"><div className="val">{pred.all_four_safe_rate}</div><div className="lbl">All-4 safe rate</div></div>
              <div className="stat"><div className="val">{pred.individual_safe_rate}</div><div className="lbl">Tile safe rate</div></div>
              <div className="stat"><div className="val">{pred.random_baseline?.prob_all_four_safe_random}</div><div className="lbl">Random baseline</div></div>
            </div>
          )
        ) : <p className="text-muted">Loading…</p>}
        {pred?.disclaimer && <div className="alert alert-info mt-1">{pred.disclaimer}</div>}
      </div>

      <div className="card">
        <h2>Historical board reconstruction candidates</h2>
        {data && (
          data.sample_size === 0 ? (
            <p className="text-muted">{data.message}</p>
          ) : (
            Object.entries(data.algorithms || {}).map(([id, s]) => (
              <div key={id} style={{ padding: '0.75rem 0', borderBottom: '1px solid var(--border)' }}>
                <strong>{id}</strong>
                <div className="text-muted" style={{ fontSize: '0.85rem' }}>
                  n={s.sample_size} · exact={s.exact_matches} · rate={s.exact_match_rate}
                </div>
              </div>
            ))
          )
        )}
        {data?.disclaimer && <div className="alert alert-info">{data.disclaimer}</div>}
      </div>
    </div>
  )
}
