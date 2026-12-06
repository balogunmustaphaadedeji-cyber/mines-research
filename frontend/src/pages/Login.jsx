import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'

export default function Login() {
  const { login, register, user } = useAuth()
  const nav = useNavigate()
  const [mode, setMode] = useState('login')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [name, setName] = useState('')
  const [error, setError] = useState(null)
  const [loading, setLoading] = useState(false)

  if (user) { nav('/'); return null }

  const submit = async (e) => {
    e.preventDefault()
    setLoading(true); setError(null)
    try {
      if (mode === 'login') await login(email, password)
      else await register(email, password, name || undefined)
      nav('/')
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="auth-wrap">
      <div className="auth-card">
        <h1>Mines Research</h1>
        <p className="sub">SportyBet / Spribe seed analysis assistant. Research only — no verified predictions.</p>
        {error && <div className="alert alert-danger">{error}</div>}
        <form onSubmit={submit} className="form-grid">
          {mode === 'register' && (
            <div className="form-row">
              <label>Display name</label>
              <input value={name} onChange={(e) => setName(e.target.value)} />
            </div>
          )}
          <div className="form-row">
            <label>Email</label>
            <input type="email" required value={email} onChange={(e) => setEmail(e.target.value)} />
          </div>
          <div className="form-row">
            <label>Password (min 8)</label>
            <input type="password" required minLength={8} value={password} onChange={(e) => setPassword(e.target.value)} />
          </div>
          <button className="btn btn-primary" style={{ width: '100%' }} disabled={loading}>
            {loading ? 'Please wait…' : mode === 'login' ? 'Log in' : 'Create account'}
          </button>
        </form>
        <p className="text-muted" style={{ marginTop: 14, fontSize: '0.85rem', textAlign: 'center' }}>
          {mode === 'login' ? (
            <>No account? <button className="btn btn-sm" type="button" onClick={() => setMode('register')}>Register</button></>
          ) : (
            <>Have an account? <button className="btn btn-sm" type="button" onClick={() => setMode('login')}>Log in</button></>
          )}
        </p>
        <div className="alert alert-info" style={{ marginTop: 16, marginBottom: 0 }}>
          Free: one prediction per eligible account. After that, each prediction costs ₦100. One successful payment unlocks one prediction round.
        </div>
      </div>
    </div>
  )
}
