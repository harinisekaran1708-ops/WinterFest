import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react'
import { api } from '../services/api'
import { useAuth } from './AuthContext'

const Ctx = createContext(null)
export const useGroup = () => useContext(Ctx)

export function GroupProvider({ children }) {
  const { user } = useAuth()
  const [groups, setGroups] = useState([])
  const [gid, setGidState] = useState(localStorage.getItem('wf_gid') || '')
  const [loading, setLoading] = useState(true)

  const reload = useCallback(async () => {
    try {
      const { groups } = await api.get('/groups')
      setGroups(groups)
      setGidState((cur) => (groups.some((g) => g.id === cur) ? cur : groups[0]?.id || ''))
    } finally { setLoading(false) }
  }, [])
  useEffect(() => { if (user) reload() }, [user, reload])

  const setGid = (id) => { localStorage.setItem('wf_gid', id); setGidState(id) }
  const group = groups.find((g) => g.id === gid) || null
  const value = useMemo(() => ({
    groups, gid, group, setGid, reload, loading,
    isAdmin: !!group && group.my_role !== 'participant',
    isSuper: !!user?.is_super_admin,
  }), [groups, gid, loading, user]) // eslint-disable-line react-hooks/exhaustive-deps
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>
}
