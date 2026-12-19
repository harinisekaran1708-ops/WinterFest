import { useState } from 'react'
import { AlertTriangle, Check, ExternalLink, Pencil, Plus, Trash2 } from 'lucide-react'
import { useGroup } from '../context/GroupContext'
import { useToast } from '../context/ToastContext'
import { useLoad } from '../hooks/useLoad'
import { api } from '../services/api'
import { Badge, Btn, Card, Empty, ErrorNote, Field, Input, Loading, Modal, NoGroup, PageHeader, Select, Textarea } from '../components/ui'
import { inr } from '../utils/format'

const blank = { name: '', description: '', image_url: '', product_url: '', price: '', category: 'Other', priority: 'medium' }

function Items({ items, onEdit, onDelete, onBuy }) {
  if (!items.length) return <Empty title="Nothing here yet">Add a few ideas so your Secret Santa knows what you like.</Empty>
  return (
    <ul className="space-y-3">
      {items.map((i) => (
        <li key={i.id} className="glass flex gap-3 p-3">
          {i.image_url && <img src={i.image_url} alt="" className="h-20 w-20 rounded-xl object-cover" loading="lazy" referrerPolicy="no-referrer" />}
          <div className="min-w-0 flex-1">
            <div className="flex flex-wrap items-center gap-2"><b className={i.purchased ? 'line-through opacity-60' : ''}>{i.name}</b><Badge tone={i.priority === 'high' ? 'bad' : i.priority === 'low' ? 'mute' : 'info'}>{i.priority}</Badge><Badge>{i.category}</Badge></div>
            {i.description && <p className="mt-1 text-sm text-slate-300">{i.description}</p>}
            <div className="mt-1 flex flex-wrap items-center gap-3 text-sm">
              <span className="font-semibold">{inr(i.price)}</span>
              {i.within_budget ? <Badge tone="ok">Within budget</Badge> : <span className="inline-flex items-center gap-1 text-amber-200"><AlertTriangle size={14} />Over budget</span>}
              {i.product_url && <a className="inline-flex items-center gap-1 text-aurora-cyan underline" href={i.product_url} target="_blank" rel="noopener noreferrer">Product link<ExternalLink size={13} /></a>}
            </div>
          </div>
          {onEdit && (
            <div className="flex flex-col gap-1">
              <button className="rounded-lg p-1.5 hover:bg-white/10" onClick={() => onBuy(i)} aria-label={i.purchased ? 'Mark not purchased' : 'Mark purchased'}><Check size={16} className={i.purchased ? 'text-emerald-300' : ''} /></button>
              <button className="rounded-lg p-1.5 hover:bg-white/10" onClick={() => onEdit(i)} aria-label={`Edit ${i.name}`}><Pencil size={16} /></button>
              <button className="rounded-lg p-1.5 hover:bg-white/10" onClick={() => onDelete(i)} aria-label={`Delete ${i.name}`}><Trash2 size={16} /></button>
            </div>
          )}
        </li>
      ))}
    </ul>
  )
}

export default function Wishlist() {
  const { gid, group, reload } = useGroup()
  const toast = useToast()
  const [tab, setTab] = useState('mine')
  const [edit, setEdit] = useState(null)
  const [err, setErr] = useState('')
  const [budget, setBudget] = useState('')
  const mine = useLoad(() => (gid && group?.my_role !== 'super' ? api.get(`/groups/${gid}/wishlist`) : Promise.resolve(null)), [gid])
  const rec = useLoad(() => (gid ? api.get(`/groups/${gid}/wishlist/recipient`).catch(() => null) : Promise.resolve(null)), [gid, group?.ss_status])
  if (!group) return <NoGroup />
  if (group.my_role === 'super') return <><PageHeader title="Wishlist" /><Empty title="Wishlists belong to participants">Join the group as a participant to keep one.</Empty></>
  if (mine.loading) return <Loading />
  const d = mine.data
  if (!d) return <ErrorNote error={mine.error} />

  const save = async (e) => {
    e.preventDefault(); setErr('')
    try {
      const body = { ...edit }; delete body.within_budget
      const r = edit.id ? await api.put(`/groups/${gid}/wishlist/${edit.id}`, body) : await api.post(`/groups/${gid}/wishlist`, body)
      toast(r.warning || 'Wishlist saved', r.warning ? 'err' : 'ok'); setEdit(null); mine.reload()
    } catch (x) { setErr(x.message) }
  }
  const remove = async (i) => { try { await api.del(`/groups/${gid}/wishlist/${i.id}`); toast('Item deleted'); mine.reload() } catch (x) { toast(x.message, 'err') } }
  const buy = async (i) => { try { await api.put(`/groups/${gid}/wishlist/${i.id}`, { purchased: !i.purchased }); mine.reload() } catch (x) { toast(x.message, 'err') } }
  const saveBudget = async (e) => {
    e.preventDefault()
    try { await api.put(`/groups/${gid}/me/budget`, { budget }); toast('Budget saved'); setBudget(''); await reload(); mine.reload() } catch (x) { toast(x.message, 'err') }
  }
  const set = (k) => (e) => setEdit({ ...edit, [k]: e.target.value })

  return (
    <>
      <PageHeader title="Wishlist" subtitle="Only you and the person who drew you can see this list.">
        <Btn onClick={() => { setErr(''); setEdit({ ...blank }) }}><Plus size={16} />Add item</Btn>
      </PageHeader>
      <Card className="mb-4">
        <form onSubmit={saveBudget} className="flex flex-wrap items-end gap-3">
          <div><p className="label">Your gift budget</p><p className="text-2xl font-bold">{inr(d.budget)}</p><p className="text-xs text-slate-400">Allowed {group.min_budget && inr(group.min_budget)} to {inr(group.max_budget)}. Default is {inr(group.default_budget)}.</p></div>
          <div className="ml-auto flex gap-2"><Input type="number" step="0.01" min={group.min_budget} max={group.max_budget} placeholder="New budget" value={budget} onChange={(e) => setBudget(e.target.value)} required aria-label="New budget" className="input w-36" /><Btn kind="ghost" type="submit">Update</Btn></div>
        </form>
      </Card>
      <div className="mb-4 flex gap-2" role="tablist">
        <Btn kind={tab === 'mine' ? 'primary' : 'ghost'} role="tab" aria-selected={tab === 'mine'} onClick={() => setTab('mine')}>My wishlist</Btn>
        {rec.data && <Btn kind={tab === 'rec' ? 'primary' : 'ghost'} role="tab" aria-selected={tab === 'rec'} onClick={() => setTab('rec')}>My recipient’s wishlist</Btn>}
      </div>
      <ErrorNote error={mine.error} />
      {tab === 'mine' ? <Items items={d.items} onEdit={(i) => { setErr(''); setEdit(i) }} onDelete={remove} onBuy={buy} />
        : <><p className="mb-3 text-sm text-slate-300">{rec.data.recipient_name}’s budget is <b>{inr(rec.data.budget)}</b>. Items marked over budget cost more than that.</p><Items items={rec.data.items} /></>}
      {edit && (
        <Modal title={edit.id ? 'Edit item' : 'Add wishlist item'} onClose={() => setEdit(null)}>
          <form onSubmit={save} className="space-y-3">
            <Field label="Item name"><Input value={edit.name} onChange={set('name')} required maxLength={100} /></Field>
            <Field label="Description"><Textarea value={edit.description} onChange={set('description')} maxLength={400} /></Field>
            <div className="grid grid-cols-2 gap-3">
              <Field label="Estimated price (₹)"><Input type="number" step="0.01" min="0" value={edit.price} onChange={set('price')} required /></Field>
              <Field label="Priority"><Select value={edit.priority} onChange={set('priority')} options={['high', 'medium', 'low']} /></Field>
            </div>
            <Field label="Category"><Select value={edit.category} onChange={set('category')} options={d.categories} /></Field>
            <Field label="Product link"><Input type="url" value={edit.product_url} onChange={set('product_url')} placeholder="https://" /></Field>
            <Field label="Image link"><Input type="url" value={edit.image_url} onChange={set('image_url')} placeholder="https://" /></Field>
            <ErrorNote error={err} />
            <div className="flex justify-end gap-2"><Btn kind="ghost" type="button" onClick={() => setEdit(null)}>Cancel</Btn><Btn type="submit">Save item</Btn></div>
          </form>
        </Modal>
      )}
    </>
  )
}
