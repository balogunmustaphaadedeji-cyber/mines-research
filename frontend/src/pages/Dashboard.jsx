import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../services/api'

export default function Dashboard() {
  const [health, setHealth] = useState(null)
  const [stats, setStats] = useState(null)
  const [err, setErr] = useState(null)

  useEffect(() => {
    Promise.all([api.health(), api.statistics()])
      .then(([h, s]) => { setHealth(h); setStats(s) })
      .catch((e) => setErr(e.message))
  }, [])

  return (
    <div>
      <h1 style={{ fontSize: '1.3rem', marginBottom: '0.9rem' }}>Dashboard</h1>
      <div className="alert alert-warning">
        <strong>NO VERIFIED ALGORITHM.</strong> Spribe publishes SHA-512 of combined seeds → decimal,
        but does not document the conversion to mine positions. All candidate boards are research
        hypotheses only. Never treat predicted tiles as confirmed safe.
      </div>
      {err && <div className="alert alert-danger">API: {err}</div>}
      <div className="stats-grid mb-2">
        <div className="stat"><div className="val">{stats?.total_rounds ?? '—'}</div><div className="lbl">Rounds stored</div></div>
        <div className="stat"><div className="val">{stats?.hash_matches ?? '—'}</div><div className="lbl">Hash matches</div></div>
        <div className="stat"><div className="val">{stats?.rounds_with_exact_candidate_match ?? '—'}</div><div className="lbl">Exact candidate hits*</div></div>
        <div className="stat"><div className="val" style={{ fontSize: '0.95rem', color: 'var(--warn)' }}>UNVERIFIED</div><div className="lbl">Global status</div></div>
      </div>
      <p className="text-muted" style={{ fontSize: '0.78rem', marginBottom: '1rem' }}>
        * Exact hits on single rounds do not verify an algorithm. Multiple independent rounds required.
      </p>
      <div className="card">
        <h2>Quick actions</h2>
        <div className="btn-group">
          <Link to="/research" className="btn btn-primary">Run Research</Link>
          <Link to="/algorithms" className="btn">View Algorithms</Link>
          <Link to="/history" className="btn">History</Link>
        </div>
      </div>
      <div className="card">
        <h2>System</h2>
        {health ? (
          <ul style={{ listStyle: 'none', fontSize: '0.88rem' }}>
            <li>API: <span className="badge badge-match">{health.status}</span></li>
            <li className="mt-1">Board: <span className="badge badge-unverified">{health.board_algorithm_status}</span></li>
            <li className="mt-1 text-muted">{health.message}</li>
          </ul>
        ) : <p className="text-muted">Loading…</p>}
      </div>
      <div className="card">
        <h2>Pre-round analysis</h2>
        <div className="alert alert-info" style={{ marginBottom: 0 }}>
          <strong>NOT POSSIBLE WITH AVAILABLE INFORMATION</strong>
          <p className="mt-1" style={{ marginBottom: 0 }}>
            Server seed is only revealed after the round. The pre-round commitment hash cannot reconstruct the board.
          </p>
        </div>
      </div>
    </div>
  )
}
