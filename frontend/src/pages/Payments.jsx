import { useState } from 'react'
import { Download, QrCode, Send, ShieldCheck, Smartphone } from 'lucide-react'
import { useAuth } from '../context/AuthContext'
import { useGroup } from '../context/GroupContext'
import { useToast } from '../context/ToastContext'
import { useLoad } from '../hooks/useLoad'
import { api, downloadCsv, uploadProof } from '../services/api'
import { Badge, Btn, Card, Empty, ErrorNote, Field, Input, Loading, Modal, NoGroup, PageHeader, Select, Stat } from '../components/ui'
import { day, inr, statusLabel } from '../utils/format'
import { Wallet, CircleDollarSign, Hourglass } from 'lucide-react'

const tone = { pending: 'mute', submitted: 'info', under_verification: 'warn', verified: 'ok', rejected: 'bad' }

function UpiCard({ gid, amount, setAmount }) {
  const q = useLoad(() => api.get(`/groups/${gid}/upi`, amount ? { amount } : undefined), [gid, amount])
  const u = q.data
  if (!u) return null
  if (!u.configured) return <Card><h2 className="font-bold">Pay by UPI</h2><p className="mt-2 text-sm text-slate-300">Your organiser has not set up a UPI ID yet.</p></Card>
  return (
    <Card>
      <h2 className="flex items-center gap-2 font-bold"><QrCode size={18} className="text-aurora-cyan" aria-hidden />Pay by UPI</h2>
      <p className="mt-1 text-sm text-slate-300">Pay to <b>{u.receiver_name}</b> ({u.upi_id}). {u.description}</p>
      <div className="mt-3 flex flex-wrap items-center gap-4">
        <img src={u.qr} alt={`UPI QR code for ${u.receiver_name}${amount ? `, amount ${amount} rupees` : ''}`} className="h-44 w-44 rounded-2xl bg-white p-2" />
        <div className="min-w-[10rem] flex-1 space-y-2">
          <Field label="Amount (₹)"><Input type="number" min="1" step="0.01" value={amount} onChange={(e) => setAmount(e.target.value)} /></Field>
          <a className="btn-primary w-full" href={u.uri}><Smartphone size={16} />Pay via UPI</a>
          <a className="btn-ghost w-full" href={u.qr} download={`winterfest-upi-${amount || 'any'}.png`}><Download size={16} />Download QR (PNG)</a>
        </div>
      </div>
      <p className="mt-3 text-xs text-slate-400">Works with Google Pay, PhonePe, Paytm and BHIM. Paying here does not mark anything as paid: after you pay, submit your transaction ID below so an admin can verify it.</p>
    </Card>
  )
}

export default function Payments() {
  const { user } = useAuth()
  const { gid, group, isAdmin } = useGroup()
  const toast = useToast()
  const [amount, setAmount] = useState('')
  const [proof, setProof] = useState(null)
  const [review, setReview] = useState(null)
  const [cfg, setCfg] = useState(null)
  const [reqAll, setReqAll] = useState(null)
  const [err, setErr] = useState('')
  const [busy, setBusy] = useState(false)
  const p = useLoad(() => (gid ? api.get(`/groups/${gid}/payments`) : Promise.resolve(null)), [gid])
  if (!group) return <NoGroup />
  if (p.loading) return <Loading />
  const d = p.data
  const participant = group.my_role !== 'super'

  const run = async (fn, ok) => { setErr(''); setBusy(true); try { await fn(); toast(ok); p.reload(); return true } catch (x) { setErr(x.message); return false } finally { setBusy(false) } }
  const submitProof = (e) => { e.preventDefault(); run(async () => {
    const key = proof.file ? await uploadProof(gid, proof.file) : undefined
    await api.post(`/groups/${gid}/payments/${proof.id}/proof`, { txn_id: proof.txn_id, reference: proof.reference, screenshot_key: key })
    setProof(null)
  }, 'Proof submitted. An admin will verify it.') }
  const decide = (e) => { e.preventDefault(); run(async () => { await api.post(`/groups/${gid}/payments/${review.p.id}/verify`, { decision: review.decision, remarks: review.remarks }); setReview(null) }, 'Review saved') }
  const viewShot = async (pay) => { try { window.open((await api.get(`/groups/${gid}/payments/${pay.id}/proof-url`)).url, '_blank', 'noopener') } catch (x) { toast(x.message, 'err') } }
  const saveCfg = (e) => { e.preventDefault(); run(async () => { await api.put(`/groups/${gid}/upi`, cfg); setCfg(null) }, 'UPI details saved') }
  const createOwn = () => run(() => api.post(`/groups/${gid}/payments`, { amount: amount || '1' }), 'Payment created')
  const sendRequests = (e) => { e.preventDefault(); run(async () => { await api.post(`/groups/${gid}/payments/request-all`, reqAll); setReqAll(null) }, 'Payment requests sent') }
  const openCfg = async () => { const u = await api.get(`/groups/${gid}/upi`); setErr(''); setCfg(u.configured ? { upi_id: u.upi_id, receiver_name: u.receiver_name, description: u.description, purpose: u.purpose, default_amount: u.default_amount } : { upi_id: '', receiver_name: '', description: '', purpose: 'WinterFest contribution', default_amount: '500' }) }
  const mineOpen = d.payments.find((x) => ['pending', 'rejected'].includes(x.status))

  return (
    <>
      <PageHeader title="Payments" subtitle="UPI payments are checked by a person, never assumed.">
        {isAdmin && <><Btn kind="ghost" onClick={openCfg}>UPI settings</Btn><Btn kind="ghost" onClick={() => setReqAll({ amount: group.default_budget, purpose: 'WinterFest contribution' })}>Request from everyone</Btn>
          <Btn kind="ghost" onClick={() => run(async () => { const r = await api.post(`/groups/${gid}/payments/remind`); toast(`${r.reminded} reminder(s) sent`) }, 'Done')}>Send reminders</Btn>
          <Btn kind="ghost" onClick={() => downloadCsv(gid, 'payments').catch((x) => toast(x.message, 'err'))}>Export CSV</Btn></>}
      </PageHeader>
      <ErrorNote error={p.error || err} />
      <div className="grid grid-cols-3 gap-3">
        <Stat icon={Wallet} label="Total expense" value={inr(d.total_expense)} />
        <Stat icon={CircleDollarSign} label={isAdmin ? 'Verified paid' : 'I have paid'} value={inr(d.summary.paid)} />
        <Stat icon={Hourglass} label={isAdmin ? 'Pending' : 'I still owe'} value={inr(d.summary.pending)} />
      </div>
      <div className="mt-4 grid gap-4 lg:grid-cols-2">
        <div>
          <UpiCard gid={gid} amount={amount || mineOpen?.amount || ''} setAmount={setAmount} />
          {participant && !mineOpen && <Btn kind="ghost" className="mt-3" onClick={createOwn} disabled={!amount}>Create a payment of ₹{amount || '…'} to track</Btn>}
        </div>
        <div className="space-y-3">
          {d.payments.length === 0 && <Empty title="No payments yet">{isAdmin ? 'Use “Request from everyone” to ask for contributions.' : 'When your organiser requests money it will show here.'}</Empty>}
          {d.payments.map((x) => (
            <Card key={x.id}>
              <div className="flex items-start justify-between gap-2">
                <div><p className="font-semibold">{isAdmin ? x.user_name : x.purpose}</p><p className="text-sm text-slate-300">{isAdmin && `${x.purpose} · `}{inr(x.amount)}</p></div>
                <Badge tone={tone[x.status]}>{statusLabel(x.status)}</Badge>
              </div>
              {x.txn_id && <p className="mt-2 text-xs text-slate-400">Txn {x.txn_id}{x.submitted_at && ` · ${day(x.submitted_at)}`}{x.reference && ` · Ref ${x.reference}`}</p>}
              {x.remarks && <p className="mt-1 text-sm text-slate-200">Admin note: {x.remarks}</p>}
              <div className="mt-3 flex flex-wrap gap-2">
                {x.user_id === user.id && ['pending', 'rejected'].includes(x.status) && <Btn kind="ghost" onClick={() => { setErr(''); setProof({ id: x.id, txn_id: '', reference: '', file: null }) }}><Send size={15} />Submit payment proof</Btn>}
                {x.has_screenshot && <Btn kind="ghost" onClick={() => viewShot(x)}>View screenshot</Btn>}
                {isAdmin && ['submitted', 'under_verification'].includes(x.status) && <Btn onClick={() => { setErr(''); setReview({ p: x, decision: 'verified', remarks: '' }) }}><ShieldCheck size={15} />Review</Btn>}
              </div>
            </Card>
          ))}
        </div>
      </div>
      {proof && (
        <Modal title="Submit payment proof" onClose={() => setProof(null)}>
          <form onSubmit={submitProof} className="space-y-3">
            <Field label="UPI transaction ID" hint="Find it in your payment app under the completed payment."><Input value={proof.txn_id} onChange={(e) => setProof({ ...proof, txn_id: e.target.value })} required minLength={6} maxLength={40} /></Field>
            <Field label="Reference number (optional)"><Input value={proof.reference} onChange={(e) => setProof({ ...proof, reference: e.target.value })} maxLength={60} /></Field>
            <Field label="Screenshot (optional, PNG/JPG, max 5 MB)"><input className="input" type="file" accept="image/png,image/jpeg,image/webp" onChange={(e) => setProof({ ...proof, file: e.target.files[0] })} /></Field>
            <ErrorNote error={err} />
            <div className="flex justify-end gap-2"><Btn kind="ghost" type="button" onClick={() => setProof(null)}>Cancel</Btn><Btn type="submit" busy={busy}>Submit for verification</Btn></div>
          </form>
        </Modal>
      )}
      {review && (
        <Modal title={`Review ${review.p.user_name}’s payment`} onClose={() => setReview(null)}>
          <form onSubmit={decide} className="space-y-3">
            <p className="text-sm">Amount {inr(review.p.amount)} · Txn <b>{review.p.txn_id}</b> {review.p.reference && `· Ref ${review.p.reference}`}</p>
            <p className="text-xs text-slate-400">Check this transaction in your own bank or UPI app before you verify.</p>
            <Field label="Decision"><Select value={review.decision} onChange={(e) => setReview({ ...review, decision: e.target.value })} options={[{ value: 'verified', label: 'Verify: money received' }, { value: 'under_verification', label: 'Mark as under verification' }, { value: 'rejected', label: 'Reject' }]} /></Field>
            <Field label={review.decision === 'rejected' ? 'Reason (required)' : 'Remarks (optional)'}><Input value={review.remarks} onChange={(e) => setReview({ ...review, remarks: e.target.value })} required={review.decision === 'rejected'} maxLength={300} /></Field>
            <ErrorNote error={err} />
            <div className="flex justify-end gap-2"><Btn kind="ghost" type="button" onClick={() => setReview(null)}>Cancel</Btn><Btn type="submit" busy={busy}>Save decision</Btn></div>
          </form>
        </Modal>
      )}
      {cfg && (
        <Modal title="UPI payment details" onClose={() => setCfg(null)}>
          <form onSubmit={saveCfg} className="space-y-3">
            <Field label="Receiver name"><Input value={cfg.receiver_name} onChange={(e) => setCfg({ ...cfg, receiver_name: e.target.value })} required maxLength={50} /></Field>
            <Field label="UPI ID" hint="Example format: name@bank. Double-check it: payments go straight to this ID."><Input value={cfg.upi_id} onChange={(e) => setCfg({ ...cfg, upi_id: e.target.value })} required /></Field>
            <Field label="Bank or description"><Input value={cfg.description} onChange={(e) => setCfg({ ...cfg, description: e.target.value })} maxLength={120} /></Field>
            <Field label="Payment purpose (shown in the UPI note)"><Input value={cfg.purpose} onChange={(e) => setCfg({ ...cfg, purpose: e.target.value })} maxLength={80} /></Field>
            <Field label="Default amount (₹)"><Input type="number" step="0.01" min="1" value={cfg.default_amount} onChange={(e) => setCfg({ ...cfg, default_amount: e.target.value })} required /></Field>
            <ErrorNote error={err} />
            <div className="flex justify-end gap-2"><Btn kind="ghost" type="button" onClick={() => setCfg(null)}>Cancel</Btn><Btn type="submit" busy={busy}>Save UPI details</Btn></div>
          </form>
        </Modal>
      )}
      {reqAll && (
        <Modal title="Request payment from everyone" onClose={() => setReqAll(null)}>
          <form onSubmit={sendRequests} className="space-y-3">
            <Field label="Amount per person (₹)"><Input type="number" step="0.01" min="1" value={reqAll.amount} onChange={(e) => setReqAll({ ...reqAll, amount: e.target.value })} required /></Field>
            <Field label="Purpose"><Input value={reqAll.purpose} onChange={(e) => setReqAll({ ...reqAll, purpose: e.target.value })} maxLength={80} /></Field>
            <ErrorNote error={err} />
            <div className="flex justify-end gap-2"><Btn kind="ghost" type="button" onClick={() => setReqAll(null)}>Cancel</Btn><Btn type="submit" busy={busy}>Send requests</Btn></div>
          </form>
        </Modal>
      )}
    </>
  )
}
