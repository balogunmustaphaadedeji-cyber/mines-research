import { useEffect, useState } from 'react'
import { api } from '../services/api'

export default function History() {
  const [rounds, setRounds] = useState([])
  const [search, setSearch] = useState('')
  const [selected, setSelected] = useState(null)
  const [error, setError] = useState(null)

  const load = () => {
    api.listRounds({ search: search || undefined, limit: 100 })
      .then(setRounds)
      .catch((e) => setError(e.message))
  }
  useEffect(() => { load() }, [])

  const del = async (id) => {
    if (!confirm(`Delete round #${id}?`)) return
    await api.deleteRound(id)
    load()
    if (selected?.id === id) setSelected(null)
  }

  return (
    <div>
      <h1 style={{ fontSize: '1.3rem', marginBottom: '0.9rem' }}>History</h1>
      <div className="card">
        <div style={{ display: 'flex', gap: '0.4rem', marginBottom: '0.85rem', flexWrap: 'wrap' }}>
          <input style={{ flex: 1, minWidth: 140 }} placeholder="Search…" value={search}
            onChange={(e) => setSearch(e.target.value)} onKeyDown={(e) => e.key === 'Enter' && load()} />
          <button className="btn" onClick={load}>Search</button>
          <a className="btn" href={api.exportCsvUrl()}>Export CSV</a>
        </div>
        {error && <div className="alert alert-danger">{error}</div>}
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>ID</th><th>Created</th><th>Mines</th><th>Hash</th><th>Exact?</th><th>Best algo</th><th></th>
              </tr>
            </thead>
            <tbody>
              {rounds.map((r) => (
                <tr key={r.id}>
                  <td>{r.id}</td>
                  <td style={{ whiteSpace: 'nowrap' }}>{r.created_at?.slice(0, 19)}</td>
                  <td>{r.mine_count}</td>
                  <td>
                    <span className={`badge badge-${
                      r.hash_verification === 'MATCH' ? 'match' :
                      r.hash_verification === 'NO_MATCH' ? 'nomatch' : 'unchecked'
                    }`}>{r.hash_verification}</span>
                  </td>
                  <td>
                    {r.any_exact_match
                      ? <span className="badge badge-exact">YES</span>
                      : <span className="badge badge-unverified">NO</span>}
                  </td>
                  <td className="text-muted" style={{ fontSize: '0.8rem' }}>{r.best_match_algorithm || '—'}</td>
                  <td>
                    <button className="btn btn-sm" onClick={() => setSelected(r)}>View</button>{' '}
                    <button className="btn btn-sm btn-danger" onClick={() => del(r.id)}>Del</button>
                  </td>
                </tr>
              ))}
              {rounds.length === 0 && <tr><td colSpan={7} className="text-muted">No rounds yet.</td></tr>}
            </tbody>
          </table>
        </div>
      </div>
      {selected && (
        <div className="card">
          <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '0.6rem' }}>
            <h2>Round #{selected.id}</h2>
            <button className="btn btn-sm" onClick={() => setSelected(null)}>Close</button>
          </div>
          <div style={{ display: 'grid', gap: '0.35rem', fontSize: '0.88rem' }}>
            <div><span className="text-muted">Server:</span> <span className="mono">{selected.server_seed}</span></div>
            <div><span className="text-muted">Client:</span> <span className="mono">{selected.client_seed}</span></div>
            <div><span className="text-muted">Nonce:</span> {selected.nonce || '—'}</div>
            <div><span className="text-muted">SHA-512:</span> <span className="mono">{selected.sha512_hash}</span></div>
            <div><span className="text-muted">Actual mines:</span> {JSON.stringify(selected.actual_mine_positions)}</div>
            <div><span className="text-muted">Any exact match:</span> {String(selected.any_exact_match)}</div>
            <div><span className="text-muted">Best algo:</span> {selected.best_match_algorithm || '—'}</div>
            <div><span className="text-muted">Notes:</span> {selected.notes || '—'}</div>
          </div>
        </div>
      )}
    </div>
  )
}
