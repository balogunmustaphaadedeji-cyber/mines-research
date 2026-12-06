import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import api from '../services/api'
import MinesBoard from '../components/MinesBoard'

export default function Predict() {
  const { user, refresh, health } = useAuth()
  const [cfg, setCfg] = useState(null)
  const [mines, setMines] = useState(['', '', ''])
  const [clientSeed, setClientSeed] = useState('')
  const [serverSeed, setServerSeed] = useState('')
  const [serverHash, setServerHash] = useState('')
  const [seedStatus, setSeedStatus] = useState('unknown')
  const [nonce, setNonce] = useState('')
  const [running, setRunning] = useState(false)
  const [error, setError] = useState('')
  const [result, setResult] = useState(null)

  useEffect(() => { api.predictConfig().then(setCfg).catch(() => {}) }, [])

  const freeLeft = user?.free_predictions_remaining ?? 0
  const credits = user?.unused_payment_credits ?? 0
  const canPredict = freeLeft > 0 || credits > 0
  const price = health?.price_per_round_naira ?? cfg?.price_per_round_naira ?? 100
  const locked = !canPredict

  const setMine = (i, v) => { const n = [...mines]; n[i] = v; setMines(n) }

  const run = async () => {
    setError(''); setResult(null)
    const prev = mines.map((m) => parseInt(m, 10))
    if (prev.some((n) => !n || n < 1 || n > 25) || new Set(prev).size !== 3) {
      setError('Enter 3 unique mine positions between 1 and 25.'); return
    }
    if (!clientSeed.trim()) { setError('Client seed is required.'); return }
    if (seedStatus === 'revealed' && !serverSeed.trim()) { setError('Revealed status requires server seed.'); return }
    if (locked) { setError(`No free predictions or credits. Pay ₦${price} for one round.`); return }

    setRunning(true)
    try {
      const data = await api.predictRun({
        previous_mines: prev,
        client_seed: clientSeed.trim(),
        server_seed: serverSeed.trim() || null,
        server_seed_hash: serverHash.trim() || null,
        seed_status: seedStatus,
        nonce: nonce || null,
      })
      setResult(data)
      await refresh()
    } catch (e) { setError(e.message) }
    finally { setRunning(false) }
  }

  const candidates = new Set(result?.candidates || result?.predicted_positions || [])

  return (
    <div>
      <h1 className="page-title">Prediction</h1>
      <div className="alert alert-warning">
        3 mines · 4 candidates · 12,650 combinations. Experimental — <strong>not guaranteed</strong>.
      </div>
      {locked && (
        <div className="alert alert-danger">
          No free predictions or payment credits. <Link to="/account">Pay ₦{Number(price).toLocaleString()} for one prediction</Link>.
        </div>
      )}
      {!locked && freeLeft > 0 && <div className="alert alert-info">{freeLeft} free prediction(s) remaining.</div>}
      {!locked && freeLeft <= 0 && credits > 0 && <div className="alert alert-info">{credits} payment credit(s) available — one will be used.</div>}

      <div className="card">
        <h2>A. Previous mines (3)</h2>
        <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
          {[0, 1, 2].map((i) => (
            <input key={i} type="number" min={1} max={25} placeholder={`Mine ${i + 1}`} value={mines[i]}
              onChange={(e) => setMine(i, e.target.value)} disabled={locked || running}
              style={{ width: 90, background: 'var(--bg)', border: '1px solid var(--border)', borderRadius: 8, padding: '0.5rem' }} />
          ))}
        </div>
      </div>
      <div className="card">
        <h2>B. Client seed</h2>
        <input className="mono" style={{ width: '100%', background: 'var(--bg)', border: '1px solid var(--border)', borderRadius: 8, padding: '0.6rem' }}
          value={clientSeed} onChange={(e) => setClientSeed(e.target.value)} disabled={locked || running} />
      </div>
      <div className="card">
        <h2>C. Server seed status</h2>
        <div style={{ display: 'flex', gap: 12, flexWrap: 'wrap', marginBottom: 10 }}>
          {['unknown', 'hidden', 'revealed'].map((s) => (
            <label key={s}><input type="radio" name="ss" checked={seedStatus === s} onChange={() => setSeedStatus(s)} disabled={locked || running} /> {s}</label>
          ))}
        </div>
        {seedStatus === 'revealed' && (
          <input className="mono" style={{ width: '100%', marginBottom: 8, background: 'var(--bg)', border: '1px solid var(--border)', borderRadius: 8, padding: '0.6rem' }}
            value={serverSeed} onChange={(e) => setServerSeed(e.target.value)} disabled={locked || running} placeholder="Server seed" />
        )}
        <input className="mono" style={{ width: '100%', background: 'var(--bg)', border: '1px solid var(--border)', borderRadius: 8, padding: '0.6rem' }}
          value={serverHash} onChange={(e) => setServerHash(e.target.value)} disabled={locked || running} placeholder="Server seed hash (optional)" />
        <input style={{ width: '100%', marginTop: 8, background: 'var(--bg)', border: '1px solid var(--border)', borderRadius: 8, padding: '0.6rem' }}
          value={nonce} onChange={(e) => setNonce(e.target.value)} disabled={locked || running} placeholder="Nonce (optional)" />
      </div>
      {error && <div className="alert alert-danger">{error}</div>}
      <button className="btn btn-primary" onClick={run} disabled={locked || running} style={{ marginBottom: 16 }}>
        {running ? 'Running…' : 'Generate prediction'}
      </button>
      {result && (
        <div className="card">
          <h2>Suggested tiles</h2>
          <p style={{ fontSize: 13, opacity: 0.8 }}>
            {result.round_id} · {result.algorithm_version} · {result.is_free ? 'Free' : `Paid ₦${result.amount_paid_naira}`}
          </p>
          <div style={{ fontSize: 24, fontWeight: 700, margin: '12px 0' }}>
            {(result.candidates || result.predicted_positions || []).join(' · ')}
          </div>
          <MinesBoard highlighted={[...candidates]} />
          <p style={{ fontSize: 12, marginTop: 12, opacity: 0.75 }}>{result.disclaimer}</p>
          <Link to="/rounds" className="btn" style={{ marginTop: 8 }}>My Rounds — submit review</Link>
        </div>
      )}
    </div>
  )
}
