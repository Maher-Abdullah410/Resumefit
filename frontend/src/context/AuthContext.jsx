import { createContext, useContext, useEffect, useState } from 'react'
import { api, setAccessToken } from '../services/api.js'

const AuthContext = createContext(null)
export const useAuth = () => useContext(AuthContext)

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    api
      .refresh()
      .then((d) => {
        setAccessToken(d.access_token)
        setUser(d.user)
      })
      .catch(() => {})
      .finally(() => setLoading(false))
  }, [])

  const login = async (email, password, totpCode = null) => {
    const payload = { email, password }
    if (totpCode) payload.totp_code = totpCode
    const d = await api.login(payload)
    setAccessToken(d.access_token)
    setUser(d.user)
    return d
  }

  const refreshUser = async () => {
    const me = await api.me()
    setUser(me)
    return me
  }

  const logout = async () => {
    await api.logout().catch(() => {})
    setAccessToken(null)
    setUser(null)
  }

  return (
    <AuthContext.Provider value={{ user, loading, login, logout, refreshUser, setUser }}>
      {children}
    </AuthContext.Provider>
  )
}
