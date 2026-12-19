import { useEffect, useRef } from 'react'
import { X } from 'lucide-react'

export const Card = ({ className = '', children, ...p }) => <section className={`glass p-4 sm:p-5 ${className}`} {...p}>{children}</section>

export const Btn = ({ kind = 'primary', className = '', busy, children, ...p }) => (
  <button className={`btn-${kind} ${className}`} disabled={busy || p.disabled} {...p}>{busy ? 'Working…' : children}</button>
)

export const Field = ({ label, hint, children }) => (
  <label className="block"><span className="label">{label}</span>{children}{hint && <span className="mt-1 block text-xs text-slate-400">{hint}</span>}</label>
)
export const Input = (p) => <input className="input" {...p} />
export const Textarea = (p) => <textarea className="input min-h-[80px]" {...p} />
export const Select = ({ options, ...p }) => (
  <select className="input" {...p}>{options.map((o) => (typeof o === 'string' ? <option key={o} value={o}>{o}</option> : <option key={o.value} value={o.value}>{o.label}</option>))}</select>
)

const tones = { ok: 'bg-emerald-400/15 text-emerald-200', warn: 'bg-amber-400/15 text-amber-200', bad: 'bg-rose-400/15 text-rose-200', info: 'bg-cyan-400/15 text-cyan-200', mute: 'bg-white/10 text-slate-300' }
export const Badge = ({ tone = 'mute', children }) => <span className={`inline-block rounded-full px-2.5 py-0.5 text-xs font-semibold ${tones[tone]}`}>{children}</span>

export const Stat = ({ icon: Icon, label, value, sub }) => (
  <Card>
    <div className="flex items-center gap-2 text-sm text-slate-300"><Icon size={16} className="text-aurora-cyan" aria-hidden />{label}</div>
    <div className="mt-2 text-2xl font-bold">{value}</div>
    {sub && <div className="mt-1 text-xs text-slate-400">{sub}</div>}
  </Card>
)

export const PageHeader = ({ title, subtitle, children }) => (
  <div className="mb-5 flex flex-wrap items-end justify-between gap-3">
    <div><h1 className="text-2xl font-extrabold tracking-tight sm:text-3xl">{title}</h1>{subtitle && <p className="mt-1 max-w-prose text-sm text-slate-300">{subtitle}</p>}</div>
    <div className="flex flex-wrap gap-2">{children}</div>
  </div>
)

export const Empty = ({ title, children }) => (
  <div className="rounded-2xl border border-dashed border-white/15 p-8 text-center"><p className="font-semibold">{title}</p><p className="mt-1 text-sm text-slate-400">{children}</p></div>
)

export const ErrorNote = ({ error }) => (error ? <p role="alert" className="rounded-xl border border-rose-400/40 bg-rose-500/10 px-3 py-2 text-sm text-rose-200">{error}</p> : null)
export const Loading = () => <p className="p-6 text-sm text-slate-400" role="status">Loading…</p>

export function Modal({ title, onClose, children }) {
  const ref = useRef(null)
  useEffect(() => {
    const onKey = (e) => e.key === 'Escape' && onClose()
    document.addEventListener('keydown', onKey)
    ref.current?.querySelector('input,select,textarea,button')?.focus()
    return () => document.removeEventListener('keydown', onKey)
  }, [onClose])
  return (
    <div className="fixed inset-0 z-50 flex items-end justify-center bg-black/60 p-0 sm:items-center sm:p-4" onMouseDown={(e) => e.target === e.currentTarget && onClose()}>
      <div ref={ref} role="dialog" aria-modal="true" aria-label={title} className="glass max-h-[92vh] w-full max-w-lg overflow-y-auto rounded-b-none bg-night-800 p-5 sm:rounded-b-2xl">
        <div className="mb-4 flex items-center justify-between"><h2 className="text-lg font-bold">{title}</h2>
          <button onClick={onClose} className="rounded-lg p-1 hover:bg-white/10" aria-label="Close"><X size={20} /></button></div>
        {children}
      </div>
    </div>
  )
}

export const NoGroup = () => <Empty title="You are not in a group yet">Go to My Groups and join with an invitation code.</Empty>
