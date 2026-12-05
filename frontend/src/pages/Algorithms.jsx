import { useEffect, useState } from 'react'
import { api } from '../services/api'

export default function Algorithms() {
  const [data, setData] = useState(null)
  useEffect(() => { api.algorithms().then(setData).catch(console.error) }, [])
  return (
    <div>
      <h1 style={{ fontSize: '1.3rem', marginBottom: '0.9rem' }}>Algorithms</h1>
      <div className="alert alert-warning">
        <strong>Global status: NO_VERIFIED_ALGORITHM</strong>
        <p className="mt-1" style={{ marginBottom: 0 }}>{data?.note}</p>
      </div>
      <div className="card">
        {(data?.algorithms || []).map((a) => (
          <div key={a.id} style={{ padding: '0.75rem 0', borderBottom: '1px solid var(--border)' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', gap: '0.5rem' }}>
              <strong>{a.name}</strong>
              <span className="badge badge-unverified">{a.status}</span>
            </div>
            <p className="text-muted mt-1" style={{ fontSize: '0.85rem' }}>{a.description}</p>
          </div>
        ))}
        {!data && <p className="text-muted">Loading…</p>}
      </div>
      <div className="card">
        <h2>How to evaluate a candidate</h2>
        <ol style={{ paddingLeft: '1.2rem', fontSize: '0.88rem', color: 'var(--muted)' }}>
          <li>Collect several completed SportyBet rounds with revealed server seed and known mine positions.</li>
          <li>Run Research for each, pasting actual mine positions.</li>
          <li>Review exact matches in History and statistics.</li>
          <li>Only consistent multi-round exact matches justify considering a candidate further.</li>
        </ol>
      </div>
    </div>
  )
}
