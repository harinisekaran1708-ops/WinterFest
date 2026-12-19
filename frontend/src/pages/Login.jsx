import { useMemo, useState } from 'react'
import { Snowflake } from 'lucide-react'
import { useAuth } from '../context/AuthContext'
import { MODE, confirmSignUp, resendCode } from '../services/auth'
import { Btn, ErrorNote, Field, Input } from '../components/ui'

const DEMO = [['Super admin', 'admin'], ['Group admin (Harini)', 'harini'], ['Jeevasri', 'jeevasri'], ['Devika', 'devika'], ['Vithula', 'vithula']]

export default function Login() {
  const { signIn, signUp } = useAuth()
  const [view, setView] = useState('in') // in | up | confirm
  const [f, setF] = useState({ name: '', email: '', password: '', code: '' })
  const [error, setError] = useState('')
  const [info, setInfo] = useState('')
  const [busy, setBusy] = useState(false)
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value })
  const flakes = useMemo(() => Array.from({ length: 28 }, (_, i) => ({ left: `${(i * 37) % 100}%`, dur: 9 + ((i * 7) % 11), delay: -((i * 3) % 12), size: 3 + (i % 4) })), [])

  const run = (fn) => async (e) => {
    e.preventDefault(); setBusy(true); setError(''); setInfo('')
    try { await fn() } catch (err) { setError(err.message) } finally { setBusy(false) }
  }
  const submit = run(async () => {
    if (view === 'in') return signIn(f.email, f.password)
    if (view === 'up') {
      const r = await signUp(f.name, f.email, f.password)
      if (!r.confirmed) { setView('confirm'); setInfo('We emailed you a verification code.') }
      return
    }
    await confirmSignUp(f.email, f.code); setView('in'); setInfo('Email verified. You can sign in now.')
  })

  return (
    <div className="relative flex min-h-screen items-center justify-center overflow-hidden p-4">
      <div className="snow" aria-hidden>{flakes.map((s, i) => <i key={i} style={{ left: s.left, animationDuration: `${s.dur}s`, animationDelay: `${s.delay}s`, width: s.size, height: s.size }} />)}</div>
      <div className="relative grid w-full max-w-4xl gap-8 md:grid-cols-2 md:items-center">
        <div>
          <div className="flex items-center gap-2 text-3xl font-extrabold"><Snowflake className="text-aurora-cyan" size={32} aria-hidden />WinterFest</div>
          <p className="mt-4 text-4xl font-extrabold leading-tight tracking-tight sm:text-5xl">One place for the whole hostel’s winter.</p>
          <p className="mt-4 max-w-md text-slate-300">Draw Secret Santa names, split party costs, collect UPI payments, plan the potluck and vote on the New Year trip. No more twelve WhatsApp groups.</p>
        </div>
        <form onSubmit={submit} className="glass space-y-4 bg-night-900/70 p-6">
          <h1 className="text-xl font-bold">{view === 'in' ? 'Sign in' : view === 'up' ? 'Create your account' : 'Verify your email'}</h1>
          {view === 'up' && <Field label="Your name"><Input value={f.name} onChange={set('name')} required maxLength={60} autoComplete="name" /></Field>}
          <Field label="Email"><Input type="email" value={f.email} onChange={set('email')} required autoComplete="email" /></Field>
          {view !== 'confirm' && <Field label="Password" hint={view === 'up' ? 'At least 10 characters with upper and lower case letters and a number.' : undefined}>
            <Input type="password" value={f.password} onChange={set('password')} required minLength={8} autoComplete={view === 'in' ? 'current-password' : 'new-password'} /></Field>}
          {view === 'confirm' && <Field label="Verification code"><Input value={f.code} onChange={set('code')} required inputMode="numeric" autoComplete="one-time-code" /></Field>}
          <ErrorNote error={error} />
          {info && <p className="text-sm text-cyan-200" role="status">{info}</p>}
          <Btn type="submit" busy={busy} className="w-full">{view === 'in' ? 'Sign in' : view === 'up' ? 'Create account' : 'Verify email'}</Btn>
          <div className="flex justify-between text-sm text-slate-300">
            {view === 'in' ? <button type="button" className="underline" onClick={() => { setView('up'); setError('') }}>New here? Create an account</button>
              : <button type="button" className="underline" onClick={() => { setView('in'); setError('') }}>Back to sign in</button>}
            {view === 'confirm' && <button type="button" className="underline" onClick={() => resendCode(f.email).then(() => setInfo('Code sent again.'), (e) => setError(e.message))}>Resend code</button>}
          </div>
          {MODE === 'local' && view === 'in' && (
            <div className="rounded-xl border border-amber-300/30 bg-amber-300/10 p-3 text-xs text-amber-100">
              <p className="font-semibold">Local demo mode: never use in production</p>
              <p className="mt-1">Password for every demo account: <code>Winter@2026</code></p>
              <div className="mt-2 flex flex-wrap gap-1.5">{DEMO.map(([l, k]) => <button type="button" key={k} className="rounded-lg bg-white/10 px-2 py-1 hover:bg-white/20" onClick={() => setF({ ...f, email: `${k}@winterfest.local`, password: 'Winter@2026' })}>{l}</button>)}</div>
            </div>
          )}
        </form>
      </div>
    </div>
  )
}
