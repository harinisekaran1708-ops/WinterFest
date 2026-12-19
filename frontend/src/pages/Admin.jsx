import { useState } from 'react'
import { Copy, Download, RefreshCw, Trash2 } from 'lucide-react'
import { Navigate } from 'react-router-dom'
import { useGroup } from '../context/GroupContext'
import { useToast } from '../context/ToastContext'
import { useLoad } from '../hooks/useLoad'
import { api, downloadCsv } from '../services/api'
import { Badge, Btn, Card, ErrorNote, Field, Input, Loading, Select, Textarea, PageHeader } from '../components/ui'
import { day } from '../utils/format'

export default function Admin() {
  const { gid, group, isAdmin, isSuper, reload } = useGroup()
  const toast = useToast()
  const [add, setAdd] = useState({ name: '', email: '', role: 'participant' })
  const [ev, setEv] = useState({ name: '', type: 'party', date: '', location: '' })
  const [st, setSt] = useState(null)
  const [err, setErr] = useState('')
  const mem = useLoad(() => (gid && isAdmin ? api.get(`/groups/${gid}/members`) : Promise.resolve(null)), [gid, isAdmin])
  const evs = useLoad(() => (gid && isAdmin ? api.get(`/groups/${gid}/events`) : Promise.resolve(null)), [gid, isAdmin])
  const audit = useLoad(() => (gid && isAdmin ? api.get(`/groups/${gid}/audit`) : Promise.resolve(null)), [gid, isAdmin])
  if (!isAdmin) return <Navigate to="/" replace />
  if (mem.loading) return <Loading />
  const settings = st || { name: group.name, description: group.description, default_budget: group.default_budget, min_budget: group.min_budget, max_budget: group.max_budget }

  const run = async (fn, ok, after) => { setErr(''); try { await fn(); toast(ok); after?.() ; audit.reload() } catch (x) { setErr(x.message) } }
  const addMember = (e) => { e.preventDefault(); run(() => api.post(`/groups/${gid}/members`, add), 'Participant added', () => { setAdd({ name: '', email: '', role: 'participant' }); mem.reload() }) }
  const patch = (m, body, ok) => run(() => api.put(`/groups/${gid}/members/${m.user_id}`, body), ok, mem.reload)
  const edit = (m) => { const name = prompt('Name', m.name); if (name === null) return; const email = prompt('Contact email (used for notifications)', m.email || ''); if (email === null) return; patch(m, { name, email }, 'Participant updated') }
  const remove = (m) => confirm(`Remove ${m.name} from the group?`) && run(() => api.del(`/groups/${gid}/members/${m.user_id}`), 'Removed', mem.reload)
  const saveSettings = (e) => { e.preventDefault(); run(() => api.put(`/groups/${gid}`, settings), 'Settings saved', () => { setSt(null); reload() }) }
  const addEvent = (e) => { e.preventDefault(); run(() => api.post(`/groups/${gid}/events`, ev), 'Event added', () => { setEv({ name: '', type: 'party', date: '', location: '' }); evs.reload() }) }
  const s = (k) => (e) => setSt({ ...settings, [k]: e.target.value })
  const code = group.invite_code

  return (
    <>
      <PageHeader title="Admin panel" subtitle={group.name} />
      <ErrorNote error={err || mem.error} />
      <div className="mt-3 grid gap-4 lg:grid-cols-2">
        <Card>
          <h2 className="font-bold">Invitation code</h2>
          <div className="mt-2 flex items-center gap-2"><code className="rounded-lg bg-white/10 px-3 py-2 text-lg tracking-widest">{code}</code>
            <Btn kind="ghost" onClick={() => navigator.clipboard.writeText(code).then(() => toast('Code copied'))} aria-label="Copy code"><Copy size={16} /></Btn>
            <Btn kind="ghost" onClick={() => confirm('The old code will stop working. Continue?') && run(() => api.post(`/groups/${gid}/invite/rotate`), 'New code created', reload)} aria-label="Create a new code"><RefreshCw size={16} /></Btn></div>
          <p className="mt-2 text-xs text-slate-400">Share it privately. Anyone with this code can join.</p>
          <h2 className="mb-2 mt-6 font-bold">Reports</h2>
          <div className="flex flex-wrap gap-2">{['participants', 'expenses', 'payments'].map((k) => <Btn key={k} kind="ghost" onClick={() => downloadCsv(gid, k).catch((x) => setErr(x.message))}><Download size={15} />{k[0].toUpperCase() + k.slice(1)} CSV</Btn>)}</div>
        </Card>
        <Card>
          <h2 className="mb-3 font-bold">Budget and group settings</h2>
          <form onSubmit={saveSettings} className="space-y-3">
            <Field label="Group name"><Input value={settings.name} onChange={s('name')} required maxLength={80} /></Field>
            <Field label="Description"><Textarea value={settings.description} onChange={s('description')} maxLength={500} /></Field>
            <div className="grid grid-cols-3 gap-2">
              <Field label="Default ₹"><Input type="number" step="0.01" value={settings.default_budget} onChange={s('default_budget')} required /></Field>
              <Field label="Minimum ₹"><Input type="number" step="0.01" value={settings.min_budget} onChange={s('min_budget')} required /></Field>
              <Field label="Maximum ₹"><Input type="number" step="0.01" value={settings.max_budget} onChange={s('max_budget')} required /></Field>
            </div>
            <p className="text-xs text-slate-400">The default is a starting point. Each participant can choose their own budget between the minimum and maximum.</p>
            <Btn type="submit">Save settings</Btn>
          </form>
        </Card>
        <Card className="lg:col-span-2">
          <h2 className="mb-3 font-bold">Participants ({mem.data.members.length})</h2>
          <div className="overflow-x-auto"><table className="w-full min-w-[34rem] text-left text-sm">
            <thead className="text-slate-400"><tr><th className="py-2">Name</th><th>Email</th><th>Role</th><th>Budget</th><th /></tr></thead>
            <tbody className="divide-y divide-white/10">{mem.data.members.map((m) => (
              <tr key={m.user_id} className={m.active ? '' : 'opacity-50'}>
                <td className="py-2 font-medium">{m.name}</td><td>{m.email}</td>
                <td>{isSuper ? <select className="input w-auto py-1" aria-label={`Role of ${m.name}`} value={m.role} onChange={(e) => patch(m, { role: e.target.value }, 'Role updated')}><option value="participant">participant</option><option value="admin">admin</option></select> : <Badge tone={m.role === 'admin' ? 'info' : 'mute'}>{m.role}</Badge>}</td>
                <td>{m.budget_set ? 'Own' : 'Default'}</td>
                <td className="space-x-1 whitespace-nowrap text-right"><Btn kind="ghost" className="px-2.5 py-1.5" onClick={() => edit(m)}>Edit</Btn>
                  <Btn kind="ghost" className="px-2.5 py-1.5" onClick={() => patch(m, { active: !m.active }, m.active ? 'Deactivated' : 'Activated')}>{m.active ? 'Deactivate' : 'Activate'}</Btn>
                  <button className="rounded-lg p-2 hover:bg-white/10" onClick={() => remove(m)} aria-label={`Remove ${m.name}`}><Trash2 size={15} /></button></td>
              </tr>))}
              {mem.data.pending.map((p) => (
                <tr key={p.email} className="text-slate-300"><td className="py-2">{p.name || '(invited)'}</td><td>{p.email}</td><td><Badge tone="warn">invited</Badge></td><td /><td className="text-right"><Btn kind="ghost" className="px-2.5 py-1.5" onClick={() => run(() => api.del(`/groups/${gid}/pending/${encodeURIComponent(p.email)}`), 'Invite cancelled', mem.reload)}>Cancel</Btn></td></tr>))}
            </tbody></table></div>
          <form onSubmit={addMember} className="mt-4 grid gap-3 border-t border-white/10 pt-4 sm:grid-cols-4">
            <Field label="Name"><Input value={add.name} onChange={(e) => setAdd({ ...add, name: e.target.value })} maxLength={60} /></Field>
            <Field label="Email"><Input type="email" value={add.email} onChange={(e) => setAdd({ ...add, email: e.target.value })} required /></Field>
            <Field label="Role"><Select value={add.role} onChange={(e) => setAdd({ ...add, role: e.target.value })} options={isSuper ? ['participant', 'admin'] : ['participant']} /></Field>
            <div className="flex items-end"><Btn type="submit" className="w-full">Add participant</Btn></div>
          </form>
        </Card>
        <Card>
          <h2 className="mb-3 font-bold">Events</h2>
          <ul className="mb-3 divide-y divide-white/10 text-sm">{evs.data?.events.map((e) => <li key={e.id} className="flex items-center justify-between py-2"><span>{e.name} <span className="text-slate-400">({e.type})</span></span><span className="flex items-center gap-2 text-slate-300">{day(e.date)}<button className="rounded p-1 hover:bg-white/10" aria-label={`Delete ${e.name}`} onClick={() => run(() => api.del(`/groups/${gid}/events/${e.id}`), 'Event deleted', evs.reload)}><Trash2 size={14} /></button></span></li>)}</ul>
          <form onSubmit={addEvent} className="grid grid-cols-2 gap-3">
            <Field label="Event name"><Input value={ev.name} onChange={(e) => setEv({ ...ev, name: e.target.value })} required maxLength={80} /></Field>
            <Field label="Type"><Select value={ev.type} onChange={(e) => setEv({ ...ev, type: e.target.value })} options={['secret_santa', 'potluck', 'party', 'trip', 'other']} /></Field>
            <Field label="Date"><Input type="date" value={ev.date} onChange={(e) => setEv({ ...ev, date: e.target.value })} required /></Field>
            <Field label="Location"><Input value={ev.location} onChange={(e) => setEv({ ...ev, location: e.target.value })} maxLength={120} /></Field>
            <Btn type="submit" className="col-span-2">Add event</Btn>
          </form>
        </Card>
        <Card>
          <h2 className="mb-3 font-bold">Audit log</h2>
          <ul className="max-h-80 space-y-2 overflow-y-auto text-sm">{audit.data?.entries.map((a, i) => <li key={i}><b>{a.actor_name}</b> {a.action} <span className="text-xs text-slate-400">{day(a.at)}</span></li>)}</ul>
        </Card>
      </div>
    </>
  )
}
