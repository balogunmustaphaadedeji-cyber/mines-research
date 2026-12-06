import { createContext, useContext, useState, useEffect, useCallback } from 'react'
import api from '../services/api'

const AuthContext = createContext(null)

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null)
  const [loading, setLoading] = useState(true)
  const [health, setHealth] = useState(null)

  const refresh = useCallback(async () => {
    try {
      const token = localStorage.getItem('token')
      if (!token) {
        setUser(null)
        return null
      }
      const me = await api.me()
      setUser(me)
      return me
    } catch {
      localStorage.removeItem('token')
      setUser(null)
      return null
    }
  }, [])

  useEffect(() => {
    ;(async () => {
      try {
        const h = await api.health()
        setHealth(h)
      } catch {
        setHealth(null)
      }
      await refresh()
      setLoading(false)
    })()
  }, [refresh])

  const login = async (email, password) => {
    const data = await api.login({ email, password })
    localStorage.setItem('token', data.token)
    setUser(data.user)
    return data.user
  }

  const register = async (email, password, display_name) => {
    const data = await api.register({ email, password, display_name })
    localStorage.setItem('token', data.token)
    setUser(data.user)
    return data.user
  }

  const logout = () => {
    localStorage.removeItem('token')
    setUser(null)
  }

  return (
    <AuthContext.Provider value={{ user, loading, health, login, register, logout, refresh }}>
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth() {
  return useContext(AuthContext)
}
