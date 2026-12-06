import { useState } from 'react'
import { api } from '../services/api'
import { useAuth } from '../context/AuthContext'
import MinesBoard from '../components/MinesBoard'

const METHODS = [
  { value: 'direct', label: 'Direct (server+client)' },
  { value: 'dash', label: 'Dash' },
  { value: 'colon', label: 'Colon' },
  { value: 'server_client_nonce', label: 'Server+Client+Nonce' },
  { value: 'server_colon_client_colon_nonce', label: 'server:client:nonce' },
  { value: 'client_server', label: 'Reversed' },
]

function parsePositions(str) {
  return str.split(/[,\s]+/).map((s) => parseInt(s.trim(), 10)).filter((n) => n >= 1 && n <= 25)
}

export default function Analysis() {
  const { user, refresh } = useAuth()
  const [serverSeed, setServerSeed] = useState('')
  const [clientSeed, setClientSeed] = useState('')
  const [nonce, setNonce] = useState('')
  const [suppliedHash, setSuppliedHash] = useState('')
  const [mineCount, setMineCount] = useState(3)
  const [method, setMethod] = useState('direct')
  const [actualMines, setActualMines] = useState('')
  const [notes, setNotes] = useState('')
  const [loading, setLoading] = useState(false)
  const [result, setResult] = useState(null)
  const [error, setError] = useState(null)
  const [selected, setSelected] = useState(null)

  const locked = false // Legacy research page; paid access is enforced by the pay-per-round prediction API.

  const run = async () => {
    setLoading(true); setError(null); setResult(null); setSelected(null)
    try {
      const data = await api.research({
        server_seed: serverSeed,
        client_seed: clientSeed,
        nonce: nonce || null,
        supplied_hash: suppliedHash || null,
        mine_count: Number(mineCount),
        combination_method: method,
        actual_mine_positions: actualMines.trim() ? parsePositions(actualMines) : null,
        notes: notes || null,
        save: true,
        consume_free: true,
      })
      setResult(data)
      if (data.board?.candidates?.length) setSelected(data.board.candidates[0])
      await refresh()
    } catch (e) {
      setError(e.message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div>
      <h1 className="page-title">New Analysis</h1>
      {locked && (
        <div className="alert alert-danger">
          Free analysis used. Each additional prediction round costs ₦100. Visit Account to purchase one prediction credit.
        </div>
      )}
      <div className="alert alert-warning">
        Candidates are <strong>UNVERIFIED</strong>. Provide actual mine positions from completed rounds to test matches.
      </div>
      <div className="card">
        <div className="form-grid">
          <div className="form-row">
            <label>Server Seed</label>
            <input className="mono" value={serverSeed} onChange={(e) => setServerSeed(e.target.value)} disabled={locked} />
          </div>
          <div className="form-row">
            <label>Client Seed</label>
            <input className="mono" value={clientSeed} onChange={(e) => setClientSeed(e.target.value)} disabled={locked} />
          </div>
          <div className="form-row">
            <label>Nonce (optional)</label>
            <input value={nonce} onChange={(e) => setNonce(e.target.value)} disabled={locked} />
          </div>
          <div className="form-row">
            <label>SportyBet SHA-512 (optional)</label>
            <input className="mono" value={suppliedHash} onChange={(e) => setSuppliedHash(e.target.value)} disabled={locked} />
          </div>
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '0.75rem' }}>
            <div className="form-row">
              <label>Mine count</label>
              <select value={mineCount} onChange={(e) => setMineCount(e.target.value)} disabled={locked}>
                {Array.from({ length: 24 }, (_, i) => i + 1).map((n) => <option key={n} value={n}>{n}</option>)}
              </select>
            </div>
            <div className="form-row">
              <label>Combination</label>
              <select value={method} onChange={(e) => setMethod(e.target.value)} disabled={locked}>
                {METHODS.map((m) => <option key={m.value} value={m.value}>{m.label}</option>)}
              </select>
            </div>
          </div>
          <div className="form-row">
            <label>Actual mine positions (completed round)</label>
            <input value={actualMines} onChange={(e) => setActualMines(e.target.value)} placeholder="3, 7, 12, 19" disabled={locked} />
          </div>
          <div className="form-row">
            <label>Notes</label>
            <textarea rows={2} value={notes} onChange={(e) => setNotes(e.target.value)} disabled={locked} />
          </div>
        </div>
        <div className="btn-group">
          <button className="btn btn-primary" onClick={run} disabled={loading || locked || !serverSeed || !clientSeed}>
            {loading ? 'Running…' : 'RUN RESEARCH'}
          </button>
        </div>
      </div>
      {error && <div className="alert alert-danger">{error}</div>}
      {result && (
        <>
          <div className="card">
            <h2>Hash</h2>
            <div style={{ fontSize: '0.88rem', display: 'grid', gap: 6 }}>
              <div><span className="text-muted">Combined:</span> <span className="mono">{result.combined_string}</span></div>
              <div><span className="text-muted">SHA-512:</span> <span className="mono">{result.sha512_hash}</span></div>
              <div>
                Verification:{' '}
                <span className={`badge badge-${result.hash_verification === 'MATCH' ? 'match' : result.hash_verification === 'NO_MATCH' ? 'nomatch' : 'unchecked'}`}>
                  {result.hash_verification}
                </span>
              </div>
              {result.free_access_consumed && <div className="alert alert-info">Free access consumed for this account.</div>}
            </div>
          </div>
          <div className="card">
            <h2>Candidates (UNVERIFIED)</h2>
            <div className="alert alert-warning">{result.board?.message}</div>
            {(result.board?.candidates || []).map((c) => (
              <div key={c.algorithm_id} className={`candidate-card ${c.exact_match ? 'exact' : ''}`} onClick={() => setSelected(c)}>
                <div style={{ display: 'flex', justifyContent: 'space-between', gap: 8 }}>
                  <strong style={{ fontSize: '0.9rem' }}>{c.algorithm_name}</strong>
                  {c.exact_match === true && <span className="badge badge-exact">EXACT</span>}
                  {c.exact_match === false && <span className="badge badge-nomatch">MISMATCH</span>}
                  {c.exact_match === undefined && <span className="badge badge-unverified">UNVERIFIED</span>}
                </div>
                <div className="text-muted mt-1" style={{ fontSize: '0.8rem' }}>
                  [{(c.mine_positions || []).join(', ')}]
                </div>
              </div>
            ))}
          </div>
          {selected && (
            <div className="card">
              <h2>{selected.algorithm_name}</h2>
              <MinesBoard minePositions={selected.mine_positions} />
            </div>
          )}
        </>
      )}
    </div>
  )
}
