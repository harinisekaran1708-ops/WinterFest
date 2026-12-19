import { useState } from 'react'
import { useGroup } from '../context/GroupContext'
import { useToast } from '../context/ToastContext'
import { api } from '../services/api'
import { Badge, Btn, Card, Empty, ErrorNote, Field, Input, PageHeader, Textarea } from '../components/ui'

export default function Groups() {
  const { groups, gid, setGid, reload, isSuper } = useGroup()
  const toast = useToast()
  const [code, setCode] = useState('')
  const [err, setErr] = useState('')
  const [f, setF] = useState({ name: '', description: '', default_budget: '500', max_budget: '2000', admin_email: '' })

  const join = async (e) => {
    e.preventDefault(); setErr('')
    try { const g = await api.post('/groups/join', { code }); await reload(); setGid(g.id); setCode(''); toast(`Joined ${g.name}`) } catch (x) { setErr(x.message) }
  }
  const create = async (e) => {
    e.preventDefault(); setErr('')
    try { const g = await api.post('/groups', f); await reload(); setGid(g.id); toast('Group created'); setF({ ...f, name: '', description: '', admin_email: '' }) } catch (x) { setErr(x.message) }
  }
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value })

  return (
    <>
      <PageHeader title="My groups" subtitle="Each group has its own members, budget, payments and plans. Nobody can see another group." />
      <ErrorNote error={err} />
      <div className="mt-3 grid gap-4 lg:grid-cols-2">
        <div className="space-y-3">
          {groups.length === 0 && <Empty title="No groups yet">Ask your organiser for an invitation code and join below.</Empty>}
          {groups.map((g) => (
            <Card key={g.id} className={g.id === gid ? 'ring-2 ring-aurora-cyan/60' : ''}>
              <div className="flex items-start justify-between gap-2">
                <div><h2 className="font-bold">{g.name}</h2><p className="text-sm text-slate-300">{g.description}</p></div>
                <Badge tone={g.my_role === 'participant' ? 'mute' : 'info'}>{g.my_role === 'super' ? 'Super admin' : g.my_role === 'admin' ? 'Group admin' : 'Participant'}</Badge>
              </div>
              <Btn kind="ghost" className="mt-3" disabled={g.id === gid} onClick={() => setGid(g.id)}>{g.id === gid ? 'Current group' : 'Switch to this group'}</Btn>
            </Card>
          ))}
        </div>
        <div className="space-y-4">
          <Card>
            <h2 className="mb-3 font-bold">Join with an invitation code</h2>
            <form onSubmit={join} className="flex gap-2"><Input value={code} onChange={(e) => setCode(e.target.value)} placeholder="e.g. K7M2QX9P" required maxLength={20} aria-label="Invitation code" /><Btn type="submit">Join</Btn></form>
          </Card>
          {isSuper && (
            <Card>
              <h2 className="mb-3 font-bold">Create a group</h2>
              <form onSubmit={create} className="space-y-3">
                <Field label="Group name"><Input value={f.name} onChange={set('name')} required maxLength={80} /></Field>
                <Field label="Description"><Textarea value={f.description} onChange={set('description')} maxLength={500} /></Field>
                <div className="grid grid-cols-2 gap-3">
                  <Field label="Default budget (₹)"><Input type="number" min="1" step="0.01" value={f.default_budget} onChange={set('default_budget')} required /></Field>
                  <Field label="Maximum budget (₹)"><Input type="number" min="1" step="0.01" value={f.max_budget} onChange={set('max_budget')} required /></Field>
                </div>
                <Field label="Group admin’s email (optional)" hint="They become group admin when they sign in."><Input type="email" value={f.admin_email} onChange={set('admin_email')} /></Field>
                <Btn type="submit">Create group</Btn>
              </form>
            </Card>
          )}
        </div>
      </div>
    </>
  )
}
