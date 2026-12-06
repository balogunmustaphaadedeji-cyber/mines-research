import { useEffect, useState } from 'react'
import { api } from '../services/api'

export default function ResearchLab() {
  const [data, setData] = useState(null)
  useEffect(() => { api.algorithms().then(setData).catch(console.error) }, [])
  return (
    <div>
      <h1 className="page-title">Research Lab</h1>
      <div className="alert alert-warning">
        <strong>Global status: NO_VERIFIED_ALGORITHM</strong>
        <p className="mt-1" style={{ marginBottom: 0 }}>{data?.note}</p>
      </div>
      <div className="card">
        {(data?.algorithms || []).map((a) => (
          <div key={a.id} style={{ padding: '0.85rem 0', borderBottom: '1px solid var(--border)' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', gap: 8 }}>
              <strong>{a.name}</strong>
              <span className="badge badge-unverified">{a.status}</span>
            </div>
            <p className="text-muted mt-1" style={{ fontSize: '0.85rem' }}>{a.description}</p>
          </div>
        ))}
      </div>
      <div className="card">
        <h2>Evaluation protocol</h2>
        <ol style={{ paddingLeft: '1.2rem', color: 'var(--muted)', fontSize: '0.88rem' }}>
          <li>Store completed rounds with revealed seeds and actual mine positions.</li>
          <li>Run candidates and record exact matches / mismatches.</li>
          <li>Review Accuracy page for sample sizes and descriptive rates only.</li>
          <li>Never promote a candidate without multi-round independent matches.</li>
        </ol>
      </div>
    </div>
  )
}
