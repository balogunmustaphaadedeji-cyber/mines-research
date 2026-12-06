import { useEffect, useState } from 'react'
import { api } from '../services/api'

export default function PredictionHistory() {
  const [rows, setRows] = useState([])
  const [actual, setActual] = useState({})
  const [error, setError] = useState(null)

  const load = () => api.predictHistory().then(setRows).catch((e) => setError(e.message))
  useEffect(() => { load() }, [])

  const submitOutcome = async (id) => {
    const raw = actual[id] || ''
    const mines = raw.split(/[,\s]+/).map((x) => parseInt(x, 10)).filter((n) => n >= 1 && n <= 25)
    if (mines.length !== 3 || new Set(mines).size !== 3) {
      alert('Enter exactly 3 unique positions')
      return
    }
    await api.predictOutcome(id, mines)
    load()
  }

  return (
    <div>
      <h1 className="page-title">Prediction History</h1>
      {error && <div className="alert alert-danger">{error}</div>}
      <div className="card">
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>ID</th><th>When</th><th>Predicted (4)</th><th>Score</th><th>Reliability</th>
                <th>Actual mines</th><th>Outcome</th><th></th>
              </tr>
            </thead>
            <tbody>
              {rows.map((r) => (
                <tr key={r.id}>
                  <td>{r.id}</td>
                  <td style={{ whiteSpace: 'nowrap' }}>{r.created_at?.slice(0, 19)}</td>
                  <td>[{(r.predicted_positions || []).join(', ')}]</td>
                  <td>{r.combination_score}</td>
                  <td><span className="badge badge-unverified">{r.reliability}</span></td>
                  <td>{r.actual_mines ? JSON.stringify(r.actual_mines) : '—'}</td>
                  <td>
                    {r.actual_mines
                      ? (r.outcome_all_safe ? <span className="badge badge-exact">ALL SAFE</span>
                        : <span className="badge badge-nomatch">HITS:{r.outcome_hit_count}</span>)
                      : '—'}
                  </td>
                  <td>
                    {!r.actual_mines && (
                      <div style={{ display: 'flex', gap: 4 }}>
                        <input
                          placeholder="3,7,12"
                          value={actual[r.id] || ''}
                          onChange={(e) => setActual({ ...actual, [r.id]: e.target.value })}
                          style={{ width: 90, background: 'var(--bg)', border: '1px solid var(--border)', borderRadius: 6, padding: 4 }}
                        />
                        <button className="btn btn-sm" onClick={() => submitOutcome(r.id)}>Save</button>
                      </div>
                    )}
                  </td>
                </tr>
              ))}
              {!rows.length && <tr><td colSpan={8} className="text-muted">No predictions yet.</td></tr>}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  )
}
