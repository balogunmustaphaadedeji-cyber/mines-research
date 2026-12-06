import { useEffect, useState } from 'react'
import { useAuth } from '../context/AuthContext'
import api from '../services/api'

export default function Account() {
  const { user, refresh, health } = useAuth()
  const [cfg, setCfg] = useState(null)
  const [history, setHistory] = useState([])
  const [loading, setLoading] = useState(false)
  const [msg, setMsg] = useState('')
  const [err, setErr] = useState('')
  const [method, setMethod] = useState('paystack')
  const [bankRef, setBankRef] = useState('')
  const [pendingRef, setPendingRef] = useState('')

  useEffect(() => {
    api.paymentsConfig().then((data) => {
      setCfg(data)
      if (data.methods?.length && !data.methods.some((m) => m.code === method)) {
        setMethod(data.methods[0].code)
      }
    }).catch(() => {})
    api.paymentHistory().then((d) => setHistory(d.payments || [])).catch(() => {})
  }, [])

  const price = cfg?.price_per_round_naira ?? health?.price_per_round_naira ?? 100

  const startPay = async () => {
    setErr(''); setMsg(''); setLoading(true)
    try {
      const data = await api.initPayment({ callback_url: window.location.origin + '/account', method })
      if (method === 'paystack' && data.authorization_url) {
        window.location.href = data.authorization_url
        return
      }
      if (method === 'bank_transfer') {
        setPendingRef(data.reference)
        setMsg(data.instructions || 'Complete bank transfer and submit reference below.')
      }
    } catch (e) { setErr(e.message) }
    finally { setLoading(false) }
  }

  const verify = async (reference) => {
    setErr(''); setMsg(''); setLoading(true)
    try {
      const data = await api.verifyPayment(reference)
      setMsg(data.message || (data.status === 'success' ? 'Payment confirmed. You have one prediction credit.' : JSON.stringify(data)))
      await refresh()
      setHistory((await api.paymentHistory()).payments || [])
    } catch (e) { setErr(e.message) }
    finally { setLoading(false) }
  }

  const submitBank = async () => {
    if (!pendingRef || !bankRef.trim()) { setErr('Reference required.'); return }
    setLoading(true); setErr('')
    try {
      await api.bankSubmit({ reference: pendingRef, bank_reference: bankRef.trim() })
      setMsg('Submitted for admin confirmation. One credit unlocks after approval.')
      setPendingRef(''); setBankRef('')
      setHistory((await api.paymentHistory()).payments || [])
    } catch (e) { setErr(e.message) }
    finally { setLoading(false) }
  }

  useEffect(() => {
    const params = new URLSearchParams(window.location.search)
    const ref = params.get('reference') || params.get('trxref')
    if (ref) { verify(ref); window.history.replaceState({}, '', '/account') }
  }, [])

  return (
    <div>
      <h1 className="page-title">Account</h1>
      <div className="card">
        <h2>Access</h2>
        <p>Email: <strong>{user?.email}</strong></p>
        <p>Free predictions remaining: <strong>{user?.free_predictions_remaining ?? 0}</strong></p>
        <p>Unused payment credits: <strong>{user?.unused_payment_credits ?? 0}</strong></p>
        <p>Price per prediction: <strong>₦{Number(price).toLocaleString()}</strong></p>
        <p style={{ fontSize: 13, opacity: 0.8 }}>Each successful payment unlocks exactly one prediction. Pay again for each additional round.</p>
      </div>
      <div className="card">
        <h2>Pay for one prediction</h2>
        {cfg && !cfg.payments_enabled && <div className="alert alert-warning">Payments disabled by admin.</div>}
        {cfg && method === 'paystack' && cfg.payments_enabled && !cfg.payments_ready && (
          <div className="alert alert-warning">Paystack is not configured yet. Add the Paystack keys on the server, or choose another enabled payment method.</div>
        )}
        <div style={{ margin: '12px 0' }}>
          {(cfg?.methods || [{ code: 'paystack', name: 'Paystack' }, { code: 'bank_transfer', name: 'Bank transfer' }]).map((m) => (
            <label key={m.code} style={{ display: 'block', marginBottom: 6 }}>
              <input type="radio" name="pm" checked={method === m.code} onChange={() => setMethod(m.code)} /> {m.name}
            </label>
          ))}
        </div>
        <button className="btn btn-primary" onClick={startPay} disabled={loading || (cfg && !cfg.payments_enabled) || (cfg && method === 'paystack' && !cfg.payments_ready)}>
          {loading ? 'Please wait…' : `Pay ₦${Number(price).toLocaleString()} for 1 prediction`}
        </button>
        {msg && <div className="alert alert-info" style={{ marginTop: 12 }}>{msg}</div>}
        {err && <div className="alert alert-danger" style={{ marginTop: 12 }}>{err}</div>}
        {pendingRef && method === 'bank_transfer' && (
          <div style={{ marginTop: 16 }}>
            <p>Reference: <code>{pendingRef}</code></p>
            <input placeholder="Bank transaction reference" value={bankRef} onChange={(e) => setBankRef(e.target.value)} style={{ width: '100%', padding: 8, marginBottom: 8 }} />
            <button className="btn" onClick={submitBank} disabled={loading}>Submit for confirmation</button>
          </div>
        )}
      </div>
      <div className="card">
        <h2>Payment history</h2>
        {history.length === 0 && <p style={{ opacity: 0.7 }}>No payments yet.</p>}
        <ul style={{ listStyle: 'none', padding: 0 }}>
          {history.map((p) => (
            <li key={p.id} style={{ padding: '8px 0', borderBottom: '1px solid var(--border)', fontSize: 14 }}>
              <code>{p.reference}</code> · ₦{p.amount_naira} · {p.method} · <strong>{p.status}</strong>
              {p.status === 'pending' && p.method === 'paystack' && (
                <button className="btn btn-sm" style={{ marginLeft: 8 }} onClick={() => verify(p.reference)}>Verify</button>
              )}
            </li>
          ))}
        </ul>
      </div>
    </div>
  )
}
