import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react'
import { api, setToken, setUnauthorizedHandler } from '../api'

const STORAGE_KEY = 'boxoffice.session'
const AuthContext = createContext(null)

function readStoredSession() {
  try {
    return JSON.parse(localStorage.getItem(STORAGE_KEY)) || null
  } catch {
    return null
  }
}

export function AuthProvider({ children }) {
  const [session, setSession] = useState(() => {
    const stored = readStoredSession()
    setToken(stored?.token ?? null) // before any child effect fires a request
    return stored
  })
  const [ready, setReady] = useState(!session)

  const apply = useCallback((next) => {
    setToken(next?.token ?? null)
    setSession(next)
    if (next) localStorage.setItem(STORAGE_KEY, JSON.stringify(next))
    else localStorage.removeItem(STORAGE_KEY)
  }, [])

  // Re-validate a stored token once on load, and sign out if the server rejects it later.
  useEffect(() => {
    setUnauthorizedHandler(() => apply(null))
    if (!session) return
    api
      .me()
      .then((user) => apply({ token: session.token, user }))
      .catch(() => apply(null))
      .finally(() => setReady(true))
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  const login = useCallback(
    async (email, password) => {
      const { access_token, user } = await api.login(email, password)
      apply({ token: access_token, user })
      return user
    },
    [apply],
  )

  const register = useCallback(
    async ({ full_name, email, password }) => {
      await api.register({ full_name, email, password })
      return login(email, password)
    },
    [login],
  )

  const logout = useCallback(() => {
    if (session?.token) api.logout().catch(() => {})
    apply(null)
  }, [session, apply])

  const value = useMemo(
    () => ({
      user: session?.user ?? null,
      isAdmin: session?.user?.role === 'admin',
      ready,
      login,
      register,
      logout,
    }),
    [session, ready, login, register, logout],
  )

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export const useAuth = () => useContext(AuthContext)
