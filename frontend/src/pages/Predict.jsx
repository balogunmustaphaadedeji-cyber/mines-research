import { useEffect, useState } from 'react'
import { useAuth } from '../context/AuthContext'
import api from '../services/api'
import MinesBoard from '../components/MinesBoard'

export default function Predict() {
  const { user, health, refreshMe } = useAuth()
  const [config, setConfig] = useState(null)
  const [mines, setMines] = useState(['', '', ''])
  const [clientSeed, setClientSeed] = useState('')
  const [serverSeed, setServerSeed] = useState('')
  const [loading, setLoading] = useState(false)
  const [result, setResult] = useState(null)
  const [error, setError] = useState('')
  const [paying, setPaying] = useState(false)

  const price = health?.price_per_round_naira ?? 100
  const canPredict = (user?.free_predictions_remaining > 0) || (user?.unused_payment_credits > 0)

  useEffect(() => {
    api.predictConfig().then(setConfig).catch(() => {})
  }, [])

  const run = async () => {
    setError('')
    setResult(null)
    const prev = mines.map((m) => parseInt(m, 10))
    if (prev.some((n) => isNaN(n) || n < 1 || n > 25) || new Set(prev).size !== 3) {
      setError('Enter 3 unique mine positions (1–25).')
      return
    }
    if (!clientSeed.trim()) {
      setError('Client seed is required.')
      return
    }
    setLoading(true)
    try {
      const res = await api.predictRun({
        previous_mines: prev,
        client_seed: clientSeed.trim(),
        server_seed: serverSeed.trim() || undefined,
        seed_status: serverSeed.trim() ? 'provided' : 'unknown',
      })
      setResult(res)
      await refreshMe()
    } catch (e) {
      if (e.status === 402) {
        setError(e.data?.detail?.message || e.message || 'Payment required')
      } else {
        setError(e.message || 'Prediction failed')
      }
    } finally {
      setLoading(false)
    }
  }

  const handlePay = async () => {
    setPaying(true)
    try {
      const res = await api.initPayment({
        callback_url: window.location.origin + '/predict',
        method: 'paystack',
      })
      if (res.authorization_url) window.location.href = res.authorization_url
    } catch (e) {
      setError(e.message || 'Payment failed')
    } finally {
      setPaying(false)
    }
  }

  return (
    <div>
      <div className="page-header">
        <h1>Prediction</h1>
        <p className="subtitle">Experimental research suggestions — not guaranteed safe tiles.</p>
      </div>

      {!canPredict && (
        <div className="alert alert-warning">
          No free predictions or credits left. Pay ₦{Number(price).toLocaleString()} for one prediction.
          <div className="mt-1">
            <button className="btn btn-primary" onClick={handlePay} disabled={paying}>
              {paying ? 'Starting…' : `Pay ₦${Number(price).toLocaleString()}`}
            </button>
          </div>
        </div>
      )}

      <div className="card">
        <h2>Input</h2>
        <div className="form-group">
          <label>Previous mine positions (3 unique, 1–25)</label>
          <div style={{ display: 'flex', gap: 8 }}>
            {[0, 1, 2].map((i) => (
              <input
                key={i}
                className="form-control"
                type="number"
                min={1}
                max={25}
                value={mines[i]}
                onChange={(e) => {
                  const next = [...mines]
                  next[i] = e.target.value
                  setMines(next)
                }}
                placeholder={`Mine ${i + 1}`}
              />
            ))}
          </div>
        </div>
        <div className="form-group">
          <label>Client seed</label>
          <input className="form-control" value={clientSeed} onChange={(e) => setClientSeed(e.target.value)} placeholder="Required" />
        </div>
        <div className="form-group">
          <label>Server seed (optional)</label>
          <input className="form-control" value={serverSeed} onChange={(e) => setServerSeed(e.target.value)} placeholder="Optional" />
        </div>
        {error && <div className="alert alert-danger">{error}</div>}
        <button className="btn btn-primary btn-lg" onClick={run} disabled={loading || !canPredict}>
          {loading ? 'Running…' : 'Generate Prediction'}
        </button>
      </div>

      {loading && (
        <div className="loading-center">
          <div className="spinner" />
          <div>Analysing combinations…</div>
        </div>
      )}

      {result && (
        <div className="card mt-2">
          <h2>Suggested safe positions</h2>
          <p className="muted">Algorithm: {result.algorithm_version} · {result.is_free ? 'Free' : 'Paid'}</p>
          <div style={{ fontSize: '1.4rem', fontWeight: 700, color: 'var(--green-dark)', margin: '12px 0' }}>
            {(result.predicted_positions || []).join(' · ')}
          </div>
          <MinesBoard
            safe={result.predicted_positions || []}
            previous={mines.map((m) => parseInt(m, 10)).filter((n) => !isNaN(n))}
          />
          <div className="alert alert-info mt-2">
            {result.disclaimer || config?.disclaimer ||
              'These are experimental research suggestions only. Not guaranteed safe tiles. Play independently with your own funds.'}
          </div>
          <p className="muted">Round ID: {result.round_id}</p>
        </div>
      )}

      {config && (
        <div className="card mt-2">
          <h3>Engine info</h3>
          <p className="muted">
            Grid 5×5 · {config.mine_count} mines · {config.candidate_count} candidates ·
            {config.combinations?.toLocaleString()} combinations · Random 4/4 baseline ≈{' '}
            {typeof config.random_baseline_4of4 === 'number'
              ? (config.random_baseline_4of4 * 100).toFixed(2) + '%'
              : '—'}
          </p>
        </div>
      )}
    </div>
  )
}
