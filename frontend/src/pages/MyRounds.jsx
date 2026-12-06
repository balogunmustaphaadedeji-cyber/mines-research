import { useEffect, useState } from 'react'
import api from '../services/api'
import MinesBoard from '../components/MinesBoard'

export default function MyRounds() {
  const [rounds, setRounds] = useState([])
  const [loading, setLoading] = useState(true)
  const [reviewRound, setReviewRound] = useState(null)
  const [form, setForm] = useState({
    outcome_label: '4/4',
    actual_mine_positions: '',
    stake_amount_naira: '',
    financial_outcome: 'not_reported',
    financial_profit_naira: '',
    comments: '',
  })
  const [submitting, setSubmitting] = useState(false)
  const [msg, setMsg] = useState('')

  const load = () => {
    setLoading(true)
    api.myRounds()
      .then((r) => setRounds(r.rounds || []))
      .catch(() => setRounds([]))
      .finally(() => setLoading(false))
  }

  useEffect(() => { load() }, [])

  const openReview = (r) => {
    setReviewRound(r)
    setForm({
      outcome_label: '4/4',
      actual_mine_positions: '',
      stake_amount_naira: '',
      financial_outcome: 'not_reported',
      financial_profit_naira: '',
      comments: '',
    })
    setMsg('')
  }

  const submitReview = async () => {
    if (!reviewRound) return
    setSubmitting(true)
    setMsg('')
    try {
      const body = {
        outcome_label: form.outcome_label,
        financial_outcome: form.financial_outcome || undefined,
        comments: form.comments || undefined,
      }
      if (form.actual_mine_positions.trim()) {
        body.actual_mine_positions = form.actual_mine_positions
          .split(/[,\s]+/)
          .map((x) => parseInt(x, 10))
          .filter((n) => !isNaN(n))
      }
      if (form.stake_amount_naira) body.stake_amount_naira = parseFloat(form.stake_amount_naira)
      if (form.financial_profit_naira) body.financial_profit_naira = parseFloat(form.financial_profit_naira)
      await api.submitReview(reviewRound.round_id, body)
      setMsg('Review submitted. Thank you.')
      setReviewRound(null)
      load()
    } catch (e) {
      setMsg(e.message || 'Failed to submit')
    } finally {
      setSubmitting(false)
    }
  }

  if (loading) return <div className="loading-center"><div className="spinner" /><div>Loading rounds…</div></div>

  return (
    <div>
      <div className="page-header">
        <h1>My Rounds</h1>
        <p className="subtitle">Your prediction history for this guest session</p>
      </div>

      {msg && <div className="alert alert-success">{msg}</div>}

      {rounds.length === 0 ? (
        <div className="card"><p className="muted">No rounds yet.</p></div>
      ) : (
        rounds.map((r) => (
          <div className="card" key={r.round_id} style={{ marginBottom: 12 }}>
            <div className="flex-between">
              <div>
                <strong style={{ fontFamily: 'monospace' }}>{r.round_id.slice(0, 13)}…</strong>
                <span className="muted" style={{ marginLeft: 10 }}>
                  {r.created_at ? new Date(r.created_at).toLocaleString() : ''}
                </span>
              </div>
              <div>
                {r.is_free ? <span className="badge badge-free">Free</span> : <span className="badge badge-paid">Paid</span>}
                {' '}
                {r.has_review
                  ? <span className="badge badge-success">{r.review?.outcome_label || 'Reviewed'}</span>
                  : <button className="btn btn-sm btn-outline" onClick={() => openReview(r)}>Submit Review</button>}
              </div>
            </div>
            <p style={{ margin: '10px 0 6px' }}>
              Suggested: <strong style={{ color: 'var(--green-dark)' }}>{(r.predicted_positions || []).join(', ')}</strong>
            </p>
            <p className="muted">Algorithm: {r.algorithm_version}</p>
            <MinesBoard safe={r.predicted_positions || []} />
          </div>
        ))
      )}

      {reviewRound && (
        <div className="modal-overlay" onClick={() => setReviewRound(null)}>
          <div className="modal" onClick={(e) => e.stopPropagation()}>
            <h2>Submit Review</h2>
            <p className="muted mb-2">Round {reviewRound.round_id.slice(0, 13)}… · User-submitted, unverified</p>
            <div className="form-group">
              <label>How many suggested positions were safe?</label>
              <select className="form-control" value={form.outcome_label} onChange={(e) => setForm({ ...form, outcome_label: e.target.value })}>
                {['4/4', '3/4', '2/4', '1/4', '0/4', 'abandoned', 'unknown'].map((o) => (
                  <option key={o} value={o}>{o}</option>
                ))}
              </select>
            </div>
            <div className="form-group">
              <label>Actual mine positions (optional, comma-separated)</label>
              <input className="form-control" value={form.actual_mine_positions} onChange={(e) => setForm({ ...form, actual_mine_positions: e.target.value })} placeholder="e.g. 3, 11, 22" />
            </div>
            <div className="form-group">
              <label>Stake amount ₦ (optional)</label>
              <input className="form-control" type="number" value={form.stake_amount_naira} onChange={(e) => setForm({ ...form, stake_amount_naira: e.target.value })} />
            </div>
            <div className="form-group">
              <label>Financial outcome (optional)</label>
              <select className="form-control" value={form.financial_outcome} onChange={(e) => setForm({ ...form, financial_outcome: e.target.value })}>
                <option value="not_reported">Not reported</option>
                <option value="win">Win</option>
                <option value="loss">Loss</option>
                <option value="break_even">Break even</option>
              </select>
            </div>
            <div className="form-group">
              <label>Profit/loss ₦ (optional)</label>
              <input className="form-control" type="number" value={form.financial_profit_naira} onChange={(e) => setForm({ ...form, financial_profit_naira: e.target.value })} />
            </div>
            <div className="form-group">
              <label>Comments</label>
              <textarea className="form-control" value={form.comments} onChange={(e) => setForm({ ...form, comments: e.target.value })} />
            </div>
            <div className="modal-actions">
              <button className="btn btn-secondary" onClick={() => setReviewRound(null)}>Cancel</button>
              <button className="btn btn-primary" onClick={submitReview} disabled={submitting}>
                {submitting ? 'Submitting…' : 'Submit'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
