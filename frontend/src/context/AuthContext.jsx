import React, { createContext, useContext, useEffect, useState } from 'react'
import { authApi } from '../services/api'

const AuthContext = createContext(null)

export function AuthProvider({ children }) {
  const [auth, setAuth] = useState({ loading: true, email: '', role: 'admin', authEnabled: false, authenticated: true })

  const refreshAuth = async () => {
    try {
      const me = await authApi.me()
      setAuth({
        loading: false,
        email: me.email,
        role: me.role,
        authEnabled: me.auth_enabled,
        authenticated: true,
      })
    } catch (err) {
      setAuth({
        loading: false,
        email: '',
        role: 'viewer',
        authEnabled: true,
        authenticated: false,
      })
    }
  }

  useEffect(() => {
    refreshAuth()
  }, [])

  const login = async (email, password) => {
    const res = await authApi.login(email, password)
    localStorage.setItem('c2c_token', res.access_token)
    await refreshAuth()
  }

  const logout = () => {
    localStorage.removeItem('c2c_token')
    refreshAuth()
  }

  return (
    <AuthContext.Provider value={{ ...auth, login, logout, refreshAuth }}>
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth() {
  return useContext(AuthContext)
}
