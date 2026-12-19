import { useMemo, useState } from 'react'
import { ArrowRight, Plus, Trash2 } from 'lucide-react'
import { useAuth } from '../context/AuthContext'
import { useGroup } from '../context/GroupContext'
import { useToast } from '../context/ToastContext'
import { useLoad } from '../hooks/useLoad'
import { api } from '../services/api'
import { Badge, Btn, Card, Empty, ErrorNote, Field, Input, Loading, Modal, NoGroup, PageHeader, Select } from '../components/ui'
import { day, inr, uuid } from '../utils/format'

export default function Expenses() {
  const { user } = useAuth()
  const { gid, group, isAdmin } = useGroup()
  const toast = useToast()
  const [form, setForm] = useState(null)
  const [err, setErr] = useState('')
  const ex = useLoad(() => (gid ? api.get(`/groups/${gid}/expenses`) : Promise.resolve(null)), [gid])
  const bal = useLoad(() => (gid ? api.get(`/groups/${gid}/balances`) : Promise.resolve(null)), [gid])
  const set = useLoad(() => (gid ? api.get(`/groups/${gid}/settlements`) : Promise.resolve(null)), [gid])
  const mem = useLoad(() => (gid ? api.get(`/groups/${gid}/members`) : Promise.resolve(null)), [gid])
  const people = useMemo(() => (mem.data?.members || []).filter((m) => m.active), [mem.data])
  if (!group) return <NoGroup />
  if (ex.loading || mem.loading) return <Loading />
  const reloadAll = () => { ex.reload(); bal.reload(); set.reload() }

  const open = () => { setErr(''); setForm({ description: '', amount: '', category: 'Food', payer_id: user.id, participants: people.map((p) => p.user_id), split_type: 'equal', split_values: {}, request_id: uuid() }) }
  const toggle = (id) => setForm({ ...form, participants: form.participants.includes(id) ? form.participants.filter((x) => x !== id) : [...form.participants, id] })
  const submit = async (e) => {
    e.preventDefault(); setErr('')
    const body = { ...form, split_values: form.split_type === 'equal' ? undefined : Object.fromEntries(form.participants.map((p) => [p, form.split_values[p] ?? ''])) }
    try { await api.post(`/groups/${gid}/expenses`, body); toast('Expense added'); setForm(null); reloadAll() } catch (x) { setErr(x.message) }
  }
  const remove = async (e) => { if (!confirm(`Delete "${e.description}"?`)) return; try { await api.del(`/groups/${gid}/expenses/${e.id}`); toast('Expense deleted'); reloadAll() } catch (x) { toast(x.message, 'err') } }
  const f = (k) => (e) => setForm({ ...form, [k]: e.target.value })

  return (
    <>
      <PageHeader title="Shared expenses" subtitle={`Total spent: ${inr(ex.data.total)}`}>
        {group.my_role !== 'super' && <Btn onClick={open}><Plus size={16} />Add expense</Btn>}
      </PageHeader>
      <ErrorNote error={ex.error} />
      <div className="grid gap-4 lg:grid-cols-5">
        <div className="space-y-3 lg:col-span-3">
          {ex.data.expenses.length === 0 && <Empty title="No expenses yet">Add the first shared cost and everyone’s share is worked out for you.</Empty>}
          {ex.data.expenses.map((e) => (
            <Card key={e.id}>
              <div className="flex items-start justify-between gap-2">
                <div><p className="font-semibold">{e.description}</p><p className="text-sm text-slate-300">{e.payer_name} paid · {day(e.created_at)}</p></div>
                <div className="text-right"><p className="text-lg font-bold">{inr(e.amount)}</p><Badge tone="info">{e.category}</Badge></div>
              </div>
              <p className="mt-2 text-xs text-slate-400">{Object.values(e.shares_named).map((s) => `${s.name} ${inr(s.share)}`).join(' · ')}</p>
              {(isAdmin || e.created_by === user.id) && <button className="mt-2 inline-flex items-center gap-1 text-xs text-rose-300 hover:underline" onClick={() => remove(e)}><Trash2 size={13} />Delete</button>}
            </Card>
          ))}
        </div>
        <div className="space-y-4 lg:col-span-2">
          <Card>
            <h2 className="mb-3 font-bold">Who pays whom</h2>
            {set.data?.settlements.length ? <ul className="space-y-2 text-sm">{set.data.settlements.map((s, i) => <li key={i} className="flex flex-wrap items-center gap-1.5"><b>{s.from_name}</b><ArrowRight size={14} aria-label="pays" /><b>{s.to_name}</b><span className="ml-auto font-semibold">{inr(s.amount)}</span></li>)}</ul> : <p className="text-sm text-slate-300">Everyone is settled up.</p>}
            <p className="mt-3 text-xs text-slate-400">Suggested transfers settle every balance with at most one fewer payment than there are people.</p>
          </Card>
          <Card>
            <h2 className="mb-3 font-bold">Balances</h2>
            <ul className="space-y-1.5 text-sm">{bal.data?.balances.map((b) => <li key={b.user_id} className="flex justify-between"><span>{b.name}</span><span className={Number(b.net) < 0 ? 'text-rose-300' : 'text-emerald-300'}>{Number(b.net) < 0 ? 'owes ' : 'gets '}{inr(Math.abs(b.net))}</span></li>)}</ul>
          </Card>
        </div>
      </div>
      {form && (
        <Modal title="Add expense" onClose={() => setForm(null)}>
          <form onSubmit={submit} className="space-y-3">
            <Field label="What was it for?"><Input value={form.description} onChange={f('description')} required maxLength={120} /></Field>
            <div className="grid grid-cols-2 gap-3">
              <Field label="Amount (₹)"><Input type="number" step="0.01" min="0.01" value={form.amount} onChange={f('amount')} required /></Field>
              <Field label="Category"><Select value={form.category} onChange={f('category')} options={ex.data.categories} /></Field>
            </div>
            <Field label="Paid by"><Select value={form.payer_id} onChange={f('payer_id')} options={people.map((p) => ({ value: p.user_id, label: p.name }))} /></Field>
            <Field label="Split"><Select value={form.split_type} onChange={f('split_type')} options={[{ value: 'equal', label: 'Equally' }, { value: 'custom', label: 'Custom amounts' }, { value: 'percent', label: 'Percentages' }]} /></Field>
            <fieldset><legend className="label">Shared between</legend>
              <div className="space-y-1.5">{people.map((p) => (
                <div key={p.user_id} className="flex items-center gap-3">
                  <label className="flex flex-1 items-center gap-2 text-sm"><input type="checkbox" checked={form.participants.includes(p.user_id)} onChange={() => toggle(p.user_id)} />{p.name}</label>
                  {form.split_type !== 'equal' && form.participants.includes(p.user_id) && <input className="input w-28 py-1.5" type="number" step="0.01" min="0" placeholder={form.split_type === 'percent' ? '%' : '₹'} aria-label={`${p.name} share`} value={form.split_values[p.user_id] ?? ''} onChange={(e) => setForm({ ...form, split_values: { ...form.split_values, [p.user_id]: e.target.value } })} />}
                </div>))}
              </div>
            </fieldset>
            <ErrorNote error={err} />
            <div className="flex justify-end gap-2"><Btn kind="ghost" type="button" onClick={() => setForm(null)}>Cancel</Btn><Btn type="submit">Save expense</Btn></div>
          </form>
        </Modal>
      )}
    </>
  )
}
