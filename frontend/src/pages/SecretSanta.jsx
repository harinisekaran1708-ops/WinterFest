import { useState } from 'react'
import { Link } from 'react-router-dom'
import { Eye, EyeOff, Gift, Mail } from 'lucide-react'
import { useGroup } from '../context/GroupContext'
import { useToast } from '../context/ToastContext'
import { useLoad } from '../hooks/useLoad'
import { api } from '../services/api'
import { Badge, Btn, Card, ErrorNote, Loading, Modal, NoGroup, PageHeader } from '../components/ui'
import { inr0 } from '../utils/format'

export default function SecretSanta() {
  const { gid, group, isAdmin, reload } = useGroup()
  const toast = useToast()
  const [shown, setShown] = useState(false)
  const [confirm, setConfirm] = useState(null)
  const [busy, setBusy] = useState(false)
  const [err, setErr] = useState('')
  const st = useLoad(() => (gid ? api.get(`/groups/${gid}/secret-santa/status`) : Promise.resolve(null)), [gid])
  const me = useLoad(() => (gid && group?.my_role !== 'super' ? api.get(`/groups/${gid}/secret-santa/me`).catch(() => null) : Promise.resolve(null)), [gid, st.data?.status])
  if (!group) return <NoGroup />
  if (st.loading) return <Loading />
  const s = st.data

  const act = async (kind) => {
    setBusy(true); setErr('')
    try {
      const r = await api.post(`/groups/${gid}/secret-santa/${kind}`)
      toast(kind === 'finalize' ? `Finalised. ${r.notified} private message(s) sent.` : kind === 'generate' ? 'Names drawn. Nobody can see them yet.' : 'Matching reset.')
      setConfirm(null); setShown(false); await reload(); st.reload()
    } catch (e) { setErr(e.message); setConfirm(null) } finally { setBusy(false) }
  }
  const labels = { none: ['Not drawn', 'mute'], generated: ['Drawn, not final', 'warn'], finalized: ['Final', 'ok'] }
  const a = me.data

  return (
    <>
      <PageHeader title="Secret Santa" subtitle="Everyone gives one gift and gets one gift. Only you can see who you drew.">
        <Badge tone={labels[s.status]?.[1]}>{labels[s.status]?.[0]}</Badge>
      </PageHeader>
      <ErrorNote error={err} />
      <div className="mt-3 grid gap-4 lg:grid-cols-2">
        {group.my_role !== 'super' && (
          <Card>
            <h2 className="mb-3 flex items-center gap-2 font-bold"><Gift size={18} className="text-aurora-cyan" aria-hidden />Your recipient</h2>
            {a?.assigned ? (
              <div className="reveal">
                <button onClick={() => setShown(!shown)} className="flex w-full items-center justify-between rounded-2xl bg-gradient-to-br from-aurora-violet/40 to-aurora-cyan/20 p-5 text-left" aria-pressed={shown}>
                  <span className="text-2xl font-extrabold">{shown ? a.recipient.name : 'Tap to reveal'}</span>
                  {shown ? <EyeOff aria-label="Hide name" /> : <Eye aria-label="Show name" />}
                </button>
                {shown && (
                  <div className="mt-4 space-y-2 text-sm">
                    <p>Your gift budget for them: <b>{inr0(a.recipient.budget)}</b></p>
                    {a.recipient.diet.length > 0 && <p>Dietary: {a.recipient.diet.join(', ')}</p>}
                    {a.recipient.diet_notes && <p>Notes: {a.recipient.diet_notes}</p>}
                    <Link className="btn-primary mt-2" to="/wishlist">See their wishlist</Link>
                  </div>
                )}
              </div>
            ) : (
              <p className="text-sm text-slate-300">{s.status === 'finalized' ? 'You were not part of this draw.' : s.status === 'generated' ? 'Names are drawn. Your organiser will finalise the draw, then you can reveal yours here.' : 'Names have not been drawn yet. Set your budget and wishlist while you wait.'}</p>
            )}
          </Card>
        )}
        {isAdmin && (
          <Card>
            <h2 className="mb-1 font-bold">Organiser controls</h2>
            <p className="mb-4 text-sm text-slate-300">{s.participants} active participants. Admins, including the super admin, can never see who drew whom.</p>
            <div className="flex flex-wrap gap-2">
              <Btn disabled={s.status !== 'none' || s.participants < 2} onClick={() => act('generate')} busy={busy}>Draw names</Btn>
              <Btn kind="ghost" disabled={s.status !== 'generated'} onClick={() => setConfirm('reset')}>Reset draw</Btn>
              <Btn disabled={s.status !== 'generated'} onClick={() => setConfirm('finalize')}><Mail size={16} />Finalise and email everyone</Btn>
            </div>
            {s.participants < 2 && <p className="mt-3 text-sm text-amber-200">You need at least 2 active participants.</p>}
            {s.status === 'finalized' && <p className="mt-3 text-sm text-slate-300">The draw is final and cannot be changed.</p>}
          </Card>
        )}
      </div>
      {confirm && (
        <Modal title={confirm === 'finalize' ? 'Finalise the draw?' : 'Reset the draw?'} onClose={() => setConfirm(null)}>
          <p className="text-sm text-slate-300">{confirm === 'finalize' ? 'Each person gets a private email with their recipient. After this the draw is locked for good.' : 'All drawn names are discarded. You can draw again.'}</p>
          <div className="mt-5 flex justify-end gap-2"><Btn kind="ghost" onClick={() => setConfirm(null)}>Cancel</Btn><Btn busy={busy} onClick={() => act(confirm)}>{confirm === 'finalize' ? 'Finalise' : 'Reset'}</Btn></div>
        </Modal>
      )}
    </>
  )
}
