import { createContext, useCallback, useContext, useEffect, useState } from 'react'
import { api } from '../services/api'
import * as auth from '../services/auth'

const Ctx = createContext(null)
export const useAuth = () => useContext(Ctx)

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null)
  const [ready, setReady] = useState(false)

  const loadProfile = useCallback(async () => {
    try { setUser(await api.get('/users/me')) } catch { setUser(null) }
  }, [])

  useEffect(() => {
    auth.getToken().then((t) => (t ? loadProfile() : null)).finally(() => setReady(true))
  }, [loadProfile])

  const value = {
    user, ready, reload: loadProfile, setUser,
    signIn: async (e, p) => { await auth.signIn(e, p); await loadProfile() },
    signUp: async (n, e, p) => { const r = await auth.signUp(n, e, p); if (r.confirmed) await loadProfile(); return r },
    signOut: () => { auth.signOut(); setUser(null) },
  }
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>
}
