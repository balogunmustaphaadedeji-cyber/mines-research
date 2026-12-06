import { useState } from 'react'
import { api } from '../services/api'
import MinesBoard from '../components/MinesBoard'

const METHODS = [
  { value: 'direct', label: 'Direct (server+client)' },
  { value: 'dash', label: 'Dash (server-client)' },
  { value: 'colon', label: 'Colon (server:client)' },
  { value: 'underscore', label: 'Underscore' },
  { value: 'client_server', label: 'Reversed (client+server)' },
  { value: 'server_client_nonce', label: 'Server+Client+Nonce' },
  { value: 'server_colon_client_colon_nonce', label: 'server:client:nonce' },
]

function parsePositions(str) {
  return str.split(/[,\s]+/).map((s) => parseInt(s.trim(), 10)).filter((n) => n >= 1 && n <= 25)
}

export default function Research() {
  const [serverSeed, setServerSeed] = useState('')
  const [clientSeed, setClientSeed] = useState('')
  const [nonce, setNonce] = useState('')
  const [suppliedHash, setSuppliedHash] = useState('')
  const [mineCount, setMineCount] = useState(3)
  const [method, setMethod] = useState('direct')
  const [actualMines, setActualMines] = useState('')
  const [notes, setNotes] = useState('')
  const [save, setSave] = useState(true)
  const [loading, setLoading] = useState(false)
  const [result, setResult] = useState(null)
  const [error, setError] = useState(null)
  const [selectedAlgo, setSelectedAlgo] = useState(null)

  const paste = async (setter) => {
    try { setter(await navigator.clipboard.readText()) } catch { alert('Clipboard denied') }
  }

  const clear = () => {
    setServerSeed(''); setClientSeed(''); setNonce(''); setSuppliedHash('')
    setActualMines(''); setNotes(''); setResult(null); setError(null); setSelectedAlgo(null)
  }

  const run = async () => {
    setLoading(true); setError(null); setResult(null); setSelectedAlgo(null)
    try {
      const actual = actualMines.trim() ? parsePositions(actualMines) : null
      const data = await api.research({
        server_seed: serverSeed,
        client_seed: clientSeed,
        nonce: nonce || null,
        supplied_hash: suppliedHash || null,
        mine_count: Number(mineCount),
        combination_method: method,
        actual_mine_positions: actual,
        notes: notes || null,
        save,
      })
      setResult(data)
      if (data.board?.candidates?.length) setSelectedAlgo(data.board.candidates[0])
    } catch (e) {
      setError(e.message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div>
      <h1 style={{ fontSize: '1.3rem', marginBottom: '0.9rem' }}>Run Research</h1>
      <div className="alert alert-warning">
        Seeds are stored exactly as entered. Candidate boards are <strong>UNVERIFIED</strong>.
        Provide actual mine positions from a completed round to test exact matches.
      </div>

      <div className="card">
        <div className="form-grid">
          <div className="form-row">
            <label>Server Seed</label>
            <div className="input-actions">
              <input className="mono" value={serverSeed} onChange={(e) => setServerSeed(e.target.value)} placeholder="Revealed server seed" />
              <button type="button" className="btn btn-sm" onClick={() => paste(setServerSeed)}>Paste</button>
              <button type="button" className="btn btn-sm" onClick={() => setServerSeed('')}>Clear</button>
            </div>
          </div>
          <div className="form-row">
            <label>Client Seed</label>
            <div className="input-actions">
              <input className="mono" value={clientSeed} onChange={(e) => setClientSeed(e.target.value)} placeholder="Client seed" />
              <button type="button" className="btn btn-sm" onClick={() => paste(setClientSeed)}>Paste</button>
              <button type="button" className="btn btn-sm" onClick={() => setClientSeed('')}>Clear</button>
            </div>
          </div>
          <div className="form-row">
            <label>Nonce (optional)</label>
            <input value={nonce} onChange={(e) => setNonce(e.target.value)} placeholder="If used" />
          </div>
          <div className="form-row">
            <label>SportyBet SHA-512 Hash (optional – for verification)</label>
            <div className="input-actions">
              <input className="mono" value={suppliedHash} onChange={(e) => setSuppliedHash(e.target.value)} placeholder="Optional" />
              <button type="button" className="btn btn-sm" onClick={() => paste(setSuppliedHash)}>Paste</button>
            </div>
          </div>
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '0.75rem' }}>
            <div className="form-row">
              <label>Mine Count</label>
              <select value={mineCount} onChange={(e) => setMineCount(e.target.value)}>
                {Array.from({ length: 24 }, (_, i) => i + 1).map((n) => <option key={n} value={n}>{n}</option>)}
              </select>
            </div>
            <div className="form-row">
              <label>Combination Method</label>
              <select value={method} onChange={(e) => setMethod(e.target.value)}>
                {METHODS.map((m) => <option key={m.value} value={m.value}>{m.label}</option>)}
              </select>
            </div>
          </div>
          <div className="form-row">
            <label>Actual Mine Positions (from completed round, 1–25)</label>
            <input value={actualMines} onChange={(e) => setActualMines(e.target.value)} placeholder="e.g. 3, 7, 12, 19" />
          </div>
          <div className="form-row">
            <label>Notes</label>
            <textarea rows={2} value={notes} onChange={(e) => setNotes(e.target.value)} />
          </div>
          <label style={{ display: 'flex', alignItems: 'center', gap: '0.4rem', fontSize: '0.88rem' }}>
            <input type="checkbox" checked={save} onChange={(e) => setSave(e.target.checked)} />
            Save round to history
          </label>
        </div>
        <div className="btn-group">
          <button className="btn btn-primary" onClick={run} disabled={loading || !serverSeed || !clientSeed}>
            {loading ? 'Running…' : 'RUN RESEARCH'}
          </button>
          <button className="btn" onClick={clear}>CLEAR</button>
        </div>
      </div>

      {error && <div className="alert alert-danger">{error}</div>}

      {result && (
        <>
          <div className="card">
            <h2>Hash Results</h2>
            <div style={{ display: 'grid', gap: '0.4rem', fontSize: '0.88rem' }}>
              <div><span className="text-muted">Combined:</span> <span className="mono">{result.combined_string}</span></div>
              <div><span className="text-muted">SHA-512:</span> <span className="mono">{result.sha512_hash}</span></div>
              <div><span className="text-muted">Decimal:</span> <span className="mono">{result.decimal_value}</span></div>
              <div>
                Verification:{' '}
                <span className={`badge badge-${
                  result.hash_verification === 'MATCH' ? 'match' :
                  result.hash_verification === 'NO_MATCH' ? 'nomatch' : 'unchecked'
                }`}>{result.hash_verification}</span>
              </div>
              {result.hash_mismatch_explanation && (
                <div className="alert alert-info mt-1">{result.hash_mismatch_explanation}</div>
              )}
              {result.saved_round_id && <div className="text-muted">Saved as round #{result.saved_round_id}</div>}
            </div>
          </div>

          <div className="card">
            <h2>Candidate Algorithms (all UNVERIFIED)</h2>
            <div className="alert alert-warning">{result.board?.message}</div>
            {result.board?.any_exact_match && (
              <div className="alert alert-success">
                At least one candidate produced an exact match on this round.
                This does <strong>not</strong> verify the algorithm globally.
              </div>
            )}
            {(result.board?.candidates || []).map((c) => (
              <div
                key={c.algorithm_id}
                className={`candidate-card ${c.exact_match ? 'exact' : ''}`}
                onClick={() => setSelectedAlgo(c)}
                style={{ cursor: 'pointer' }}
              >
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: '0.5rem' }}>
                  <strong style={{ fontSize: '0.9rem' }}>{c.algorithm_name}</strong>
                  <span>
                    {c.exact_match === true && <span className="badge badge-exact">EXACT MATCH</span>}
                    {c.exact_match === false && <span className="badge badge-nomatch">MISMATCH</span>}
                    {c.exact_match === undefined && <span className="badge badge-unverified">UNVERIFIED</span>}
                  </span>
                </div>
                <div className="text-muted mt-1" style={{ fontSize: '0.8rem' }}>
                  Mines: [{(c.mine_positions || []).join(', ')}]
                  {c.intersection !== undefined && ` · intersection ${c.intersection}`}
                </div>
              </div>
            ))}
          </div>

          {selectedAlgo && (
            <div className="card">
              <h2>Board – {selectedAlgo.algorithm_name}</h2>
              <MinesBoard minePositions={selectedAlgo.mine_positions} title={`Status: ${selectedAlgo.status || 'UNVERIFIED'}`} />
              {selectedAlgo.exact_match === false && (
                <div className="mt-2" style={{ fontSize: '0.85rem' }}>
                  <div>False positives: [{(selectedAlgo.false_positives || []).join(', ')}]</div>
                  <div>Missed mines: [{(selectedAlgo.missed_mines || []).join(', ')}]</div>
                </div>
              )}
            </div>
          )}
        </>
      )}
    </div>
  )
}
