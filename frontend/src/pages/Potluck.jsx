import { useState } from 'react'
import { Plus, Trash2 } from 'lucide-react'
import { useAuth } from '../context/AuthContext'
import { useGroup } from '../context/GroupContext'
import { useToast } from '../context/ToastContext'
import { useLoad } from '../hooks/useLoad'
import { api } from '../services/api'
import { Badge, Btn, Card, Empty, ErrorNote, Field, Input, Loading, Modal, NoGroup, PageHeader, Select, Textarea } from '../components/ui'

const blank = { dish: '', description: '', category: 'Main', diet_tags: [], custom_diet: '', allergens: '', servings: 4, status: 'planned' }

export default function Potluck() {
  const { user } = useAuth()
  const { gid, group, isAdmin } = useGroup()
  const toast = useToast()
  const [form, setForm] = useState(null)
  const [err, setErr] = useState('')
  const [dup, setDup] = useState(false)
  const q = useLoad(() => (gid ? api.get(`/groups/${gid}/potluck`) : Promise.resolve(null)), [gid])
  if (!group) return <NoGroup />
  if (q.loading) return <Loading />
  const d = q.data
  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value })
  const tag = (t) => setForm({ ...form, diet_tags: form.diet_tags.includes(t) ? form.diet_tags.filter((x) => x !== t) : [...form.diet_tags, t] })

  const save = async (e, force = false) => {
    e?.preventDefault(); setErr('')
    try {
      const body = { ...form, servings: Number(form.servings), force }
      form.id ? await api.put(`/groups/${gid}/potluck/${form.id}`, body) : await api.post(`/groups/${gid}/potluck`, body)
      toast('Dish saved'); setForm(null); setDup(false); q.reload()
    } catch (x) { setErr(x.message); setDup(x.status === 409) }
  }
  const remove = async (i) => { try { await api.del(`/groups/${gid}/potluck/${i.id}`); q.reload() } catch (x) { toast(x.message, 'err') } }
  const setStatus = async (i, status) => { try { await api.put(`/groups/${gid}/potluck/${i.id}`, { status }); q.reload() } catch (x) { toast(x.message, 'err') } }

  return (
    <>
      <PageHeader title="Winter potluck" subtitle="Bring something warm. We’ll warn you if someone already signed up for the same dish.">
        {group.my_role !== 'super' && <Btn onClick={() => { setErr(''); setDup(false); setForm({ ...blank }) }}><Plus size={16} />Add a dish</Btn>}
      </PageHeader>
      <ErrorNote error={q.error} />
      {d.items.length === 0 ? <Empty title="No dishes yet">Be the first to add one.</Empty> : (
        <div className="grid gap-3 sm:grid-cols-2">
          {d.items.map((i) => (
            <Card key={i.id}>
              <div className="flex items-start justify-between gap-2"><div><p className="font-semibold">{i.dish}</p><p className="text-sm text-slate-300">{i.contributor_name} · serves {i.servings}</p></div><Badge tone="info">{i.category}</Badge></div>
              {i.description && <p className="mt-2 text-sm text-slate-300">{i.description}</p>}
              <div className="mt-2 flex flex-wrap gap-1.5">{i.diet_tags.map((t) => <Badge key={t} tone="ok">{t}</Badge>)}{i.custom_diet && <Badge tone="ok">{i.custom_diet}</Badge>}{i.allergens && <Badge tone="warn">Allergens: {i.allergens}</Badge>}</div>
              {(isAdmin || i.user_id === user.id) && (
                <div className="mt-3 flex items-center gap-2">
                  <select className="input w-auto py-1.5" aria-label={`Status of ${i.dish}`} value={i.status} onChange={(e) => setStatus(i, e.target.value)}>{['planned', 'confirmed', 'brought'].map((s) => <option key={s}>{s}</option>)}</select>
                  <button className="ml-auto rounded-lg p-1.5 hover:bg-white/10" onClick={() => remove(i)} aria-label={`Delete ${i.dish}`}><Trash2 size={16} /></button>
                </div>
              )}
              {!(isAdmin || i.user_id === user.id) && <p className="mt-2 text-xs text-slate-400">Status: {i.status}</p>}
            </Card>
          ))}
        </div>
      )}
      {form && (
        <Modal title="Add a dish" onClose={() => setForm(null)}>
          <form onSubmit={save} className="space-y-3">
            <Field label="Dish name"><Input value={form.dish} onChange={set('dish')} required maxLength={80} /></Field>
            <Field label="Description"><Textarea value={form.description} onChange={set('description')} maxLength={300} /></Field>
            <div className="grid grid-cols-2 gap-3">
              <Field label="Category"><Select value={form.category} onChange={set('category')} options={d.categories} /></Field>
              <Field label="Servings"><Input type="number" min="1" max="500" value={form.servings} onChange={set('servings')} /></Field>
            </div>
            <fieldset><legend className="label">Dietary labels</legend><div className="flex flex-wrap gap-2">{d.diets.map((t) => <label key={t} className="flex items-center gap-1.5 rounded-lg bg-white/5 px-2.5 py-1.5 text-sm"><input type="checkbox" checked={form.diet_tags.includes(t)} onChange={() => tag(t)} />{t}</label>)}</div></fieldset>
            <Field label="Other dietary note"><Input value={form.custom_diet} onChange={set('custom_diet')} maxLength={120} /></Field>
            <Field label="Allergens"><Input value={form.allergens} onChange={set('allergens')} placeholder="e.g. nuts, milk" maxLength={120} /></Field>
            <ErrorNote error={err} />
            <div className="flex justify-end gap-2"><Btn kind="ghost" type="button" onClick={() => setForm(null)}>Cancel</Btn>{dup && <Btn kind="ghost" type="button" onClick={() => save(null, true)}>Add anyway</Btn>}<Btn type="submit">Save dish</Btn></div>
          </form>
        </Modal>
      )}
    </>
  )
}
