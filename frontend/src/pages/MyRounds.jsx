import { useEffect, useState } from 'react'
import api from '../services/api'

const OUTCOMES = [
  { value: '4/4', label: '4/4 suggested tiles safe' },
  { value: '3/4', label: '3/4 suggested tiles safe' },
  { value: '2/4', label: '2/4 suggested tiles safe' },
  { value: '1/4', label: '1/4 suggested tiles safe' },
  { value: '0/4', label: '0/4 suggested tiles safe' },
  { value: 'abandoned', label: 'Round abandoned' },
  { value: 'unknown', label: 'Result unknown' },
]

export default function MyRounds() {
  const [rounds, setRounds] = useState([])
  const [notice, setNotice] = useState('')
  const [loading, setLoading] = useState(true)
  const [selected, setSelected] = useState(null)
  const [form, setForm] = useState({
    outcome_label: '4/4',
    stake_amount_naira: '',
    financial_outcome: 'not_reported',
    financial_profit_naira: '',
    comments: '',
    actual_mines: '',
  })
  const [msg, setMsg] = useState('')
  const [err, setErr] = useState('')

  const load = () => {
    setLoading(true)
    api.myRounds()
      .then((d) => {
        setRounds(d.rounds || [])
        setNotice(d.notice || '')
      })
      .catch((e) => setErr(e.message))
      .finally(() => setLoading(false))
  }

  useEffect(() => { load() }, [])

  const submit = async () => {
    if (!selected) return
    setErr('')
    setMsg('')
    try {
      const body = {
        outcome_label: form.outcome_label,
        stake_amount_naira: form.stake_amount_naira ? parseFloat(form.stake_amount_naira) : null,
        financial_outcome: form.financial_outcome,
        financial_profit_naira: form.financial_profit_naira ? parseFloat(form.financial_profit_naira) : null,
        comments: form.comments || null,
        actual_mine_positions: form.actual_mines
          ? form.actual_mines.split(/[,\s]+/).map((x) => parseInt(x, 10)).filter((n) => n >= 1 && n <= 25)
          : null,
      }
      await api.submitReview(selected.round_id, body)
      setMsg('Review submitted. Thank you.')
      setSelected(null)
      load()
    } catch (e) {
      setErr(e.message)
    }
  }

  if (loading) return <div>Loading rounds…</div>

  return (
    <div>
      <h1 className="page-title">My Rounds</h1>
      {notice && <div className="alert alert-info">{notice}</div>}
      {err && <div className="alert alert-danger">{err}</div>}
      {msg && <div className="alert alert-success">{msg}</div>}

      {rounds.length === 0 && <p>No prediction rounds yet.</p>}

      <div className="rounds-list">
        {rounds.map((r) => (
          <div key={r.round_id} className="card" style={{ marginBottom: 12 }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', flexWrap: 'wrap', gap: 8 }}>
              <div>
                <strong>Round</strong> <code style={{ fontSize: 12 }}>{r.round_id.slice(0, 8)}…</code>
                <div style={{ fontSize: 13, opacity: 0.7 }}>
                  {r.created_at ? new Date(r.created_at).toLocaleString() : ''} · {r.algorithm_version}
                  {r.is_free ? ' · Free' : ` · ₦${r.amount_paid_naira}`}
                </div>
              </div>
              <div style={{ fontSize: 18, fontWeight: 600 }}>
                {(r.predicted_positions || []).join(' · ')}
              </div>
            </div>
            {r.review ? (
              <div style={{ marginTop: 8, fontSize: 14 }}>
                Review: <strong>{r.review.outcome_label}</strong>
                {r.review.stake_amount_naira != null && ` · Stake ₦${r.review.stake_amount_naira}`}
                {r.review.financial_outcome && r.review.financial_outcome !== 'not_reported' && (
                  <> · Financial: {r.review.financial_outcome} (user-reported)</>
                )}
              </div>
            ) : (
              <button className="btn btn-sm" style={{ marginTop: 10 }} onClick={() => { setSelected(r); setMsg(''); setErr('') }}>
                Submit Round Review
              </button>
            )}
          </div>
        ))}
      </div>

      {selected && (
        <div className="modal-backdrop" onClick={() => setSelected(null)}>
          <div className="card modal" onClick={(e) => e.stopPropagation()}>
            <h2>Submit Round Review</h2>
            <p style={{ fontSize: 13, opacity: 0.8 }}>
              Report how many of the 4 suggested tiles were safe. Accuracy and financial profit/loss are separate.
            </p>
            <label>Outcome</label>
            <select
              value={form.outcome_label}
              onChange={(e) => setForm({ ...form, outcome_label: e.target.value })}
              style={{ width: '100%', marginBottom: 10, padding: 8 }}
            >
              {OUTCOMES.map((o) => (
                <option key={o.value} value={o.value}>{o.label}</option>
              ))}
            </select>
            <label>Actual mine positions (optional, comma-separated)</label>
            <input
              value={form.actual_mines}
              onChange={(e) => setForm({ ...form, actual_mines: e.target.value })}
              placeholder="e.g. 3, 12, 21"
              style={{ width: '100%', marginBottom: 10, padding: 8 }}
            />
            <label>Stake amount (₦, optional)</label>
            <input
              type="number"
              value={form.stake_amount_naira}
              onChange={(e) => setForm({ ...form, stake_amount_naira: e.target.value })}
              style={{ width: '100%', marginBottom: 10, padding: 8 }}
            />
            <label>Financial outcome (user-reported, unverified)</label>
            <select
              value={form.financial_outcome}
              onChange={(e) => setForm({ ...form, financial_outcome: e.target.value })}
              style={{ width: '100%', marginBottom: 10, padding: 8 }}
            >
              <option value="not_reported">Not reported</option>
              <option value="win">Win</option>
              <option value="loss">Loss</option>
              <option value="break_even">Break even</option>
            </select>
            <label>Comments (optional)</label>
            <textarea
              value={form.comments}
              onChange={(e) => setForm({ ...form, comments: e.target.value })}
              rows={3}
              style={{ width: '100%', marginBottom: 12, padding: 8 }}
            />
            <div style={{ display: 'flex', gap: 8 }}>
              <button className="btn btn-primary" onClick={submit}>Submit</button>
              <button className="btn" onClick={() => setSelected(null)}>Cancel</button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
