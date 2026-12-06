import { useEffect, useState } from 'react'
import { api, getToken } from '../services/api'

export default function History() {
  const [rounds, setRounds] = useState([])
  const [selected, setSelected] = useState(null)
  const [error, setError] = useState(null)
  const load = () => api.listRounds({ limit: 100 }).then(setRounds).catch((e) => setError(e.message))
  useEffect(() => { load() }, [])

  const del = async (id) => {
    if (!confirm(`Delete #${id}?`)) return
    await api.deleteRound(id)
    load()
    if (selected?.id === id) setSelected(null)
  }

  return (
    <div>
      <h1 className="page-title">Game History</h1>
      <div className="card">
        <div style={{ marginBottom: 12 }}>
          <a className="btn btn-sm" href={api.exportCsvUrl()} onClick={(e) => {
            e.preventDefault()
            fetch(api.exportCsvUrl(), { headers: { Authorization: `Bearer ${getToken()}` } })
              .then((r) => r.text()).then((t) => {
                const blob = new Blob([t], { type: 'text/csv' })
                const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = 'rounds.csv'; a.click()
              })
          }}>Export CSV</a>
        </div>
        {error && <div className="alert alert-danger">{error}</div>}
        <div className="table-wrap">
          <table>
            <thead>
              <tr><th>ID</th><th>When</th><th>Mines</th><th>Hash</th><th>Exact</th><th></th></tr>
            </thead>
            <tbody>
              {rounds.map((r) => (
                <tr key={r.id}>
                  <td>{r.id}</td>
                  <td style={{ whiteSpace: 'nowrap' }}>{r.created_at?.slice(0, 19)}</td>
                  <td>{r.mine_count}</td>
                  <td><span className={`badge badge-${r.hash_verification === 'MATCH' ? 'match' : 'unchecked'}`}>{r.hash_verification}</span></td>
                  <td>{r.any_exact_match ? <span className="badge badge-exact">YES</span> : <span className="badge badge-unverified">NO</span>}</td>
                  <td>
                    <button className="btn btn-sm" onClick={() => setSelected(r)}>View</button>{' '}
                    <button className="btn btn-sm btn-danger" onClick={() => del(r.id)}>Del</button>
                  </td>
                </tr>
              ))}
              {!rounds.length && <tr><td colSpan={6} className="text-muted">No rounds yet.</td></tr>}
            </tbody>
          </table>
        </div>
      </div>
      {selected && (
        <div className="card">
          <div style={{ display: 'flex', justifyContent: 'space-between' }}>
            <h2>Round #{selected.id}</h2>
            <button className="btn btn-sm" onClick={() => setSelected(null)}>Close</button>
          </div>
          <div style={{ fontSize: '0.88rem', display: 'grid', gap: 4 }}>
            <div><span className="text-muted">Server:</span> <span className="mono">{selected.server_seed}</span></div>
            <div><span className="text-muted">Client:</span> <span className="mono">{selected.client_seed}</span></div>
            <div><span className="text-muted">Actual mines:</span> {JSON.stringify(selected.actual_mine_positions)}</div>
            <div><span className="text-muted">Best algo:</span> {selected.best_match_algorithm || '—'}</div>
          </div>
        </div>
      )}
    </div>
  )
}
