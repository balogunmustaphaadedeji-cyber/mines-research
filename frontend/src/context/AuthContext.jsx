import { createContext, useContext, useState, useEffect, useCallback } from 'react'
import api from '../services/api'

const AuthContext = createContext(null)

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null)
  const [admin, setAdmin] = useState(false)
  const [health, setHealth] = useState(null)
  const [loading, setLoading] = useState(true)

  const refreshMe = useCallback(async () => {
    try {
      const me = await api.me()
      setUser(me)
      return me
    } catch {
      setUser(null)
      return null
    }
  }, [])

  const ensureGuest = useCallback(async () => {
    const token = localStorage.getItem('token')
    const role = localStorage.getItem('role')
    if (role === 'admin' && token) {
      setAdmin(true)
      setLoading(false)
      try {
        const h = await api.health()
        setHealth(h)
      } catch {}
      return
    }
    if (token && role !== 'admin') {
      api.setToken(token)
      try {
        const me = await api.me()
        setUser(me)
        const h = await api.health()
        setHealth(h)
        setLoading(false)
        return
      } catch {
        localStorage.removeItem('token')
        localStorage.removeItem('role')
      }
    }
    // Create new guest session
    try {
      const res = await api.createGuest()
      localStorage.setItem('token', res.access_token)
      localStorage.setItem('role', 'guest')
      api.setToken(res.access_token)
      setUser(res.user)
      const h = await api.health()
      setHealth(h)
    } catch (e) {
      console.error('Guest session failed', e)
    }
    setLoading(false)
  }, [])

  useEffect(() => {
    ensureGuest()
  }, [ensureGuest])

  const logout = () => {
    localStorage.removeItem('token')
    localStorage.removeItem('role')
    api.setToken(null)
    setUser(null)
    setAdmin(false)
    // Recreate guest
    ensureGuest()
  }

  const adminLogin = async (code) => {
    const res = await api.adminLogin(code)
    localStorage.setItem('token', res.access_token)
    localStorage.setItem('role', 'admin')
    api.setToken(res.access_token)
    setAdmin(true)
    setUser(null)
    return res
  }

  const adminLogout = async () => {
    try { await api.adminLogout() } catch {}
    localStorage.removeItem('token')
    localStorage.removeItem('role')
    api.setToken(null)
    setAdmin(false)
    await ensureGuest()
  }

  return (
    <AuthContext.Provider value={{
      user, admin, health, loading,
      refreshMe, logout, adminLogin, adminLogout, ensureGuest,
    }}>
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth() {
  return useContext(AuthContext)
}
