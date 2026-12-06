import { useEffect, useState } from 'react'
import { useAuth } from '../context/AuthContext'
import api from '../services/api'

export default function Account() {
  const { user, health, refreshMe } = useAuth()
  const [payments, setPayments] = useState([])
  const [paying, setPaying] = useState(false)
  const [msg, setMsg] = useState('')

  const price = health?.price_per_round_naira ?? 100

  useEffect(() => {
    api.paymentHistory().then((r) => setPayments(r.payments || [])).catch(() => {})
  }, [])

  const handlePay = async () => {
    setPaying(true)
    setMsg('')
    try {
      const res = await api.initPayment({
        callback_url: window.location.origin + '/account',
        method: 'paystack',
      })
      if (res.authorization_url) window.location.href = res.authorization_url
    } catch (e) {
      setMsg(e.message || 'Payment failed')
    } finally {
      setPaying(false)
    }
  }

  return (
    <div>
      <div className="page-header">
        <h1>Account</h1>
        <p className="subtitle">Guest session details</p>
      </div>

      <div className="alert alert-info">
        {user?.session_notice ||
          'This is an anonymous guest session. Clearing browser data or switching devices may permanently lose access to this session and its history.'}
      </div>

      {msg && <div className="alert alert-danger">{msg}</div>}

      <div className="card">
        <h2>Session</h2>
        <p><strong>Name:</strong> {user?.display_name}</p>
        <p><strong>Free remaining:</strong> {user?.free_predictions_remaining ?? 0}</p>
        <p><strong>Unused credits:</strong> {user?.unused_payment_credits ?? 0}</p>
        <p><strong>Price:</strong> ₦{Number(price).toLocaleString()} per prediction</p>
        <p className="muted">Created: {user?.created_at ? new Date(user.created_at).toLocaleString() : '—'}</p>
        <button className="btn btn-primary mt-1" onClick={handlePay} disabled={paying}>
          {paying ? 'Starting…' : `Pay ₦${Number(price).toLocaleString()} for 1 prediction`}
        </button>
      </div>

      <div className="card mt-2">
        <h2>Payment history</h2>
        {payments.length === 0 ? (
          <p className="muted">No payments yet.</p>
        ) : (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Reference</th>
                  <th>Amount</th>
                  <th>Status</th>
                  <th>Used</th>
                  <th>Date</th>
                </tr>
              </thead>
              <tbody>
                {payments.map((p) => (
                  <tr key={p.id}>
                    <td style={{ fontFamily: 'monospace', fontSize: 12 }}>{p.reference?.slice(0, 16)}…</td>
                    <td>₦{p.amount_naira}</td>
                    <td><span className={`badge ${p.status === 'success' ? 'badge-success' : 'badge-warn'}`}>{p.status}</span></td>
                    <td>{p.consumed ? 'Yes' : 'No'}</td>
                    <td>{p.created_at ? new Date(p.created_at).toLocaleString() : '—'}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  )
}
