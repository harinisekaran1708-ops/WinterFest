import { useState } from 'react'
import { NavLink, Outlet } from 'react-router-dom'
import { Bell, Gift, Home, LogOut, Menu, Plane, ScrollText, Settings, ShieldCheck, Snowflake, User, Users, Utensils, Wallet, WalletCards, X } from 'lucide-react'
import { useAuth } from '../context/AuthContext'
import { useGroup } from '../context/GroupContext'

const NAV = [
  ['/', 'Dashboard', Home], ['/groups', 'My Groups', Users], ['/secret-santa', 'Secret Santa', Gift], ['/wishlist', 'Wishlist', ScrollText],
  ['/expenses', 'Expenses', Wallet], ['/payments', 'Payments', WalletCards], ['/potluck', 'Potluck', Utensils], ['/trips', 'New Year Trips', Plane],
  ['/announcements', 'Announcements', Bell], ['/profile', 'Profile', User],
]

export default function AppLayout() {
  const { user, signOut } = useAuth()
  const { groups, gid, setGid, group, isAdmin } = useGroup()
  const [open, setOpen] = useState(false)
  const items = isAdmin ? [...NAV, ['/admin', 'Admin Panel', ShieldCheck]] : NAV
  const role = user.is_super_admin ? 'Super admin' : group?.my_role === 'admin' ? 'Group admin' : 'Participant'

  const nav = (
    <nav className="flex flex-col gap-1" aria-label="Main">
      {items.map(([to, label, Icon]) => (
        <NavLink key={to} to={to} end={to === '/'} onClick={() => setOpen(false)}
          className={({ isActive }) => `flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium transition ${isActive ? 'bg-gradient-to-r from-aurora-violet/40 to-aurora-cyan/20 text-white' : 'text-slate-300 hover:bg-white/10'}`}>
          <Icon size={18} aria-hidden />{label}
        </NavLink>
      ))}
    </nav>
  )

  return (
    <div className="min-h-screen lg:flex">
      <aside className="hidden w-64 shrink-0 border-r border-white/10 bg-night-900/60 p-4 backdrop-blur lg:block">
        <div className="mb-6 flex items-center gap-2 px-2 text-xl font-extrabold"><Snowflake className="text-aurora-cyan" aria-hidden />WinterFest</div>
        {nav}
      </aside>
      {open && (
        <div className="fixed inset-0 z-40 lg:hidden" onClick={() => setOpen(false)}>
          <div className="absolute inset-0 bg-black/60" />
          <aside className="absolute left-0 top-0 h-full w-72 overflow-y-auto bg-night-900 p-4" onClick={(e) => e.stopPropagation()}>
            <div className="mb-4 flex items-center justify-between"><span className="flex items-center gap-2 text-xl font-extrabold"><Snowflake className="text-aurora-cyan" />WinterFest</span>
              <button onClick={() => setOpen(false)} aria-label="Close menu"><X /></button></div>
            {nav}
          </aside>
        </div>
      )}
      <div className="min-w-0 flex-1">
        <header className="sticky top-0 z-30 flex items-center gap-3 border-b border-white/10 bg-night-950/80 px-4 py-3 backdrop-blur">
          <button className="rounded-lg p-1.5 hover:bg-white/10 lg:hidden" onClick={() => setOpen(true)} aria-label="Open menu"><Menu /></button>
          <label className="sr-only" htmlFor="grp">Current group</label>
          <select id="grp" className="input max-w-[14rem] py-2" value={gid} onChange={(e) => setGid(e.target.value)} disabled={!groups.length}>
            {!groups.length && <option>No groups</option>}
            {groups.map((g) => <option key={g.id} value={g.id}>{g.name}</option>)}
          </select>
          <div className="ml-auto flex items-center gap-3">
            <div className="hidden text-right text-xs sm:block"><div className="font-semibold">{user.name}</div><div className="text-slate-400">{role}</div></div>
            <button className="btn-ghost px-3 py-2" onClick={signOut} aria-label="Sign out"><LogOut size={16} /></button>
          </div>
        </header>
        <main className="mx-auto max-w-6xl p-4 sm:p-6"><Outlet /></main>
      </div>
    </div>
  )
}
