import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'

export default function AdminLogin() {
  const { adminLogin, admin } = useAuth()
  const navigate = useNavigate()
  const [code, setCode] = useState('')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  if (admin) {
    navigate('/admin')
    return null
  }

  const submit = async (e) => {
    e.preventDefault()
    setError('')
    setLoading(true)
    try {
      await adminLogin(code)
      navigate('/admin')
    } catch (err) {
      setError(err.message || 'Invalid code')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="admin-login-page">
      <div className="admin-login-card">
        <h1 style={{ textAlign: 'center', marginBottom: 4 }}>Admin Access</h1>
        <p className="muted text-center mb-2">Enter the temporary admin code from server environment.</p>
        <form onSubmit={submit}>
          <div className="form-group">
            <label>Admin code</label>
            <input
              className="form-control"
              type="password"
              value={code}
              onChange={(e) => setCode(e.target.value)}
              autoFocus
              autoComplete="off"
            />
          </div>
          {error && <div className="alert alert-danger">{error}</div>}
          <button className="btn btn-primary btn-block" type="submit" disabled={loading || !code}>
            {loading ? 'Verifying…' : 'Enter admin'}
          </button>
        </form>
        <p className="muted text-center mt-2" style={{ fontSize: 12 }}>
          Session expires after 2 hours. Code is never stored in the database.
        </p>
        <p className="text-center mt-1">
          <a href="/">← Back to app</a>
        </p>
      </div>
    </div>
  )
}
