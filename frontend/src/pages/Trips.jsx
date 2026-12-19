import { useState } from 'react'
import { Plus, Trash2, Vote } from 'lucide-react'
import { useGroup } from '../context/GroupContext'
import { useToast } from '../context/ToastContext'
import { useLoad } from '../hooks/useLoad'
import { api } from '../services/api'
import { Badge, Btn, Card, Empty, ErrorNote, Field, Input, Loading, Modal, NoGroup, PageHeader, Textarea } from '../components/ui'
import { day, inr } from '../utils/format'

const blank = { name: 'New Year trip', start_date: '', end_date: '', budget: '', transport: '', accommodation: '', destinationsText: '', itineraryText: '' }

export default function Trips() {
  const { gid, group, isAdmin } = useGroup()
  const toast = useToast()
  const [form, setForm] = useState(null)
  const [err, setErr] = useState('')
  const q = useLoad(() => (gid ? api.get(`/groups/${gid}/trips`) : Promise.resolve(null)), [gid])
  if (!group) return <NoGroup />
  if (q.loading) return <Loading />
  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value })
  const act = async (fn, ok) => { try { await fn(); if (ok) toast(ok); q.reload() } catch (x) { toast(x.message, 'err') } }

  const save = async (e) => {
    e.preventDefault(); setErr('')
    const destinations = form.destinationsText.split('\n').filter((l) => l.trim()).map((l) => { const [name, cost] = l.split('|'); return { name: name.trim(), est_cost: (cost || '0').trim() || '0' } })
    const body = { name: form.name, start_date: form.start_date, end_date: form.end_date, budget: form.budget || '0', transport: form.transport, accommodation: form.accommodation, destinations, itinerary: form.itineraryText.split('\n').filter((l) => l.trim()) }
    try { await api.post(`/groups/${gid}/trips`, body); toast('Trip created'); setForm(null); q.reload() } catch (x) { setErr(x.message) }
  }

  return (
    <>
      <PageHeader title="New Year trips" subtitle="Vote on where to go. Nothing is booked or paid from here.">
        {isAdmin && <Btn onClick={() => { setErr(''); setForm({ ...blank }) }}><Plus size={16} />Plan a trip</Btn>}
      </PageHeader>
      <ErrorNote error={q.error} />
      {q.data.trips.length === 0 && <Empty title="No trips planned">{isAdmin ? 'Plan one and let everyone vote.' : 'Your admin will add trip options to vote on.'}</Empty>}
      <div className="space-y-4">
        {q.data.trips.map((t) => {
          const total = t.tally.reduce((a, b) => a + b, 0) || 1
          return (
            <Card key={t.id}>
              <div className="flex flex-wrap items-start justify-between gap-2">
                <div><h2 className="text-lg font-bold">{t.name}</h2><p className="text-sm text-slate-300">{day(t.start_date)} to {day(t.end_date)}</p></div>
                <div className="flex gap-2"><Btn kind={t.joined ? 'ghost' : 'primary'} onClick={() => act(() => api.post(`/groups/${gid}/trips/${t.id}/join`, { join: !t.joined }), t.joined ? 'Left trip' : 'You’re in')}>{t.joined ? 'Leave trip' : 'Join trip'}</Btn>
                  {isAdmin && <button className="rounded-lg p-2 hover:bg-white/10" aria-label={`Delete ${t.name}`} onClick={() => confirm('Delete this trip?') && act(() => api.del(`/groups/${gid}/trips/${t.id}`), 'Trip deleted')}><Trash2 size={16} /></button>}</div>
              </div>
              <div className="mt-4 grid gap-4 md:grid-cols-2">
                <div>
                  <h3 className="mb-2 flex items-center gap-2 text-sm font-semibold"><Vote size={15} aria-hidden />Vote for a destination</h3>
                  <ul className="space-y-2">{t.destinations.map((d, i) => (
                    <li key={i}><button className={`w-full rounded-xl border p-2.5 text-left text-sm ${t.my_vote === i ? 'border-aurora-cyan bg-aurora-cyan/10' : 'border-white/10 hover:bg-white/5'}`} onClick={() => act(() => api.post(`/groups/${gid}/trips/${t.id}/vote`, { choice: i }), 'Vote saved')} aria-pressed={t.my_vote === i}>
                      <div className="flex justify-between"><b>{d.name}</b><span>{t.tally[i]} vote{t.tally[i] === 1 ? '' : 's'}</span></div>
                      <div className="mt-1.5 h-1.5 rounded-full bg-white/10"><div className="h-full rounded-full bg-aurora-cyan" style={{ width: `${(t.tally[i] / total) * 100}%` }} /></div>
                      {Number(d.est_cost) > 0 && <div className="mt-1 text-xs text-slate-400">Estimated {inr(d.est_cost)} per person</div>}</button></li>))}</ul>
                </div>
                <div className="space-y-2 text-sm">
                  <p>Budget {inr(t.budget)}: spent <b>{inr(t.spent)}</b>, remaining <b>{inr(t.remaining)}</b></p>
                  {t.transport && <p>Transport: {t.transport}</p>}{t.accommodation && <p>Stay: {t.accommodation}</p>}
                  <p>Going ({t.participants.length}): {t.participant_names.join(', ') || 'nobody yet'}</p>
                  {t.itinerary.length > 0 && <ol className="list-inside list-decimal text-slate-300">{t.itinerary.map((l, i) => <li key={i}>{l}</li>)}</ol>}
                  <Badge tone="info">Trip costs: add expenses under the Travel category</Badge>
                </div>
              </div>
            </Card>
          )
        })}
      </div>
      {form && (
        <Modal title="Plan a trip" onClose={() => setForm(null)}>
          <form onSubmit={save} className="space-y-3">
            <Field label="Trip name"><Input value={form.name} onChange={set('name')} required maxLength={80} /></Field>
            <div className="grid grid-cols-2 gap-3"><Field label="Start"><Input type="date" value={form.start_date} onChange={set('start_date')} required /></Field><Field label="End"><Input type="date" value={form.end_date} onChange={set('end_date')} required /></Field></div>
            <Field label="Destination options" hint="One per line. Optionally add an estimated cost after a bar, like Ooty | 3000"><Textarea value={form.destinationsText} onChange={set('destinationsText')} required /></Field>
            <Field label="Total trip budget (₹)"><Input type="number" min="0" step="0.01" value={form.budget} onChange={set('budget')} /></Field>
            <Field label="Transport"><Input value={form.transport} onChange={set('transport')} maxLength={200} /></Field>
            <Field label="Accommodation"><Input value={form.accommodation} onChange={set('accommodation')} maxLength={200} /></Field>
            <Field label="Itinerary" hint="One line per day or stop"><Textarea value={form.itineraryText} onChange={set('itineraryText')} /></Field>
            <ErrorNote error={err} />
            <div className="flex justify-end gap-2"><Btn kind="ghost" type="button" onClick={() => setForm(null)}>Cancel</Btn><Btn type="submit">Create trip</Btn></div>
          </form>
        </Modal>
      )}
    </>
  )
}
