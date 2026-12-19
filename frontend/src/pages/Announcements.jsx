import { useState } from 'react'
import { Trash2 } from 'lucide-react'
import { useGroup } from '../context/GroupContext'
import { useToast } from '../context/ToastContext'
import { useLoad } from '../hooks/useLoad'
import { api } from '../services/api'
import { Btn, Card, Empty, ErrorNote, Field, Input, Loading, NoGroup, PageHeader, Textarea } from '../components/ui'
import { day } from '../utils/format'

export default function Announcements() {
  const { gid, group, isAdmin } = useGroup()
  const toast = useToast()
  const [f, setF] = useState({ title: '', body: '', notify: true })
  const [err, setErr] = useState('')
  const q = useLoad(() => (gid ? api.get(`/groups/${gid}/announcements`) : Promise.resolve(null)), [gid])
  if (!group) return <NoGroup />
  if (q.loading) return <Loading />
  const post = async (e) => {
    e.preventDefault(); setErr('')
    try { const r = await api.post(`/groups/${gid}/announcements`, f); toast(f.notify ? `Posted. ${r.emailed} email(s) sent.` : 'Posted'); setF({ title: '', body: '', notify: true }); q.reload() } catch (x) { setErr(x.message) }
  }
  const del = async (a) => { try { await api.del(`/groups/${gid}/announcements/${a.id}`); q.reload() } catch (x) { toast(x.message, 'err') } }
  return (
    <>
      <PageHeader title="Announcements" subtitle="News from your organisers." />
      <div className="grid gap-4 lg:grid-cols-5">
        <div className="space-y-3 lg:col-span-3">
          <ErrorNote error={q.error} />
          {q.data.announcements.length === 0 && <Empty title="No announcements yet">Updates from your admins will appear here.</Empty>}
          {q.data.announcements.map((a) => (
            <Card key={a.id}><div className="flex justify-between gap-2"><div><h2 className="font-bold">{a.title}</h2><p className="text-xs text-slate-400">{a.author_name} · {day(a.created_at)}</p></div>
              {isAdmin && <button className="rounded-lg p-1.5 hover:bg-white/10" onClick={() => del(a)} aria-label={`Delete ${a.title}`}><Trash2 size={16} /></button>}</div>
              <p className="mt-2 whitespace-pre-wrap text-sm text-slate-200">{a.body}</p></Card>
          ))}
        </div>
        {isAdmin && (
          <Card className="h-fit lg:col-span-2">
            <h2 className="mb-3 font-bold">Post an announcement</h2>
            <form onSubmit={post} className="space-y-3">
              <Field label="Title"><Input value={f.title} onChange={(e) => setF({ ...f, title: e.target.value })} required maxLength={100} /></Field>
              <Field label="Message"><Textarea value={f.body} onChange={(e) => setF({ ...f, body: e.target.value })} required maxLength={1500} /></Field>
              <label className="flex items-center gap-2 text-sm"><input type="checkbox" checked={f.notify} onChange={(e) => setF({ ...f, notify: e.target.checked })} />Also email every member</label>
              <ErrorNote error={err} /><Btn type="submit">Post announcement</Btn>
            </form>
          </Card>
        )}
      </div>
    </>
  )
}
