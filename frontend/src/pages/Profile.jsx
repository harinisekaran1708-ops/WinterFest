import { useState } from 'react'
import { useAuth } from '../context/AuthContext'
import { useToast } from '../context/ToastContext'
import { api } from '../services/api'
import { Btn, Card, ErrorNote, Field, Input, PageHeader, Textarea } from '../components/ui'

const DIETS = ['Vegetarian', 'Vegan', 'Non-Vegetarian', 'Jain', 'Gluten-Free', 'Dairy-Free']

export default function Profile() {
  const { user, setUser, signOut } = useAuth()
  const toast = useToast()
  const [f, setF] = useState({ name: user.name, diet: user.diet, diet_notes: user.diet_notes })
  const [err, setErr] = useState('')
  const toggle = (d) => setF({ ...f, diet: f.diet.includes(d) ? f.diet.filter((x) => x !== d) : [...f.diet, d] })
  const save = async (e) => {
    e.preventDefault(); setErr('')
    try { setUser(await api.put('/users/me', f)); toast('Profile saved') } catch (x) { setErr(x.message) }
  }
  return (
    <>
      <PageHeader title="Your profile" subtitle="Your Secret Santa sees your dietary needs, nothing else from here." />
      <Card className="max-w-xl">
        <form onSubmit={save} className="space-y-4">
          <Field label="Email"><Input value={user.email} disabled /></Field>
          <Field label="Name"><Input value={f.name} onChange={(e) => setF({ ...f, name: e.target.value })} required maxLength={60} /></Field>
          <fieldset><legend className="label">Dietary preferences</legend><div className="flex flex-wrap gap-2">{DIETS.map((d) => <label key={d} className="flex items-center gap-1.5 rounded-lg bg-white/5 px-2.5 py-1.5 text-sm"><input type="checkbox" checked={f.diet.includes(d)} onChange={() => toggle(d)} />{d}</label>)}</div></fieldset>
          <Field label="Other requirements or allergies"><Textarea value={f.diet_notes} onChange={(e) => setF({ ...f, diet_notes: e.target.value })} maxLength={300} /></Field>
          <ErrorNote error={err} />
          <div className="flex gap-2"><Btn type="submit">Save profile</Btn><Btn kind="ghost" type="button" onClick={signOut}>Sign out</Btn></div>
        </form>
      </Card>
    </>
  )
}
