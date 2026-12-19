import { Link } from 'react-router-dom'
import { CalendarDays, Gift, ListChecks, PiggyBank, Receipt, Users, Utensils, Wallet } from 'lucide-react'
import { useAuth } from '../context/AuthContext'
import { useGroup } from '../context/GroupContext'
import { useLoad } from '../hooks/useLoad'
import { api } from '../services/api'
import { Card, Empty, ErrorNote, Loading, NoGroup, PageHeader, Stat } from '../components/ui'
import { day, inr0 } from '../utils/format'

const SS = { none: 'Not drawn yet', generated: 'Drawn, awaiting organiser', finalized: 'Ready: reveal your name' }

export default function Dashboard() {
  const { user } = useAuth()
  const { gid, group, isAdmin, loading } = useGroup()
  const { data: s, error } = useLoad(() => (gid ? api.get(`/groups/${gid}/summary`) : Promise.resolve(null)), [gid])
  if (loading) return <Loading />
  if (!group) return <><PageHeader title={`Hi ${user.name}`} /><NoGroup /><Link className="btn-primary mt-4" to="/groups">Join a group</Link></>
  const heading = user.is_super_admin ? 'Super admin overview' : isAdmin ? 'Group admin dashboard' : `Hi ${user.name.split(' ')[0]}`
  return (
    <>
      <PageHeader title={heading} subtitle={group.name} />
      <ErrorNote error={error} />
      {s && (
        <>
          <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
            <Stat icon={Users} label="Total members" value={s.total_members} />
            <Stat icon={PiggyBank} label="Event budget" value={inr0(s.event_budget)} sub={`My budget ${s.my_budget ? inr0(s.my_budget) : 'n/a'}`} />
            <Stat icon={Gift} label="My Secret Santa" value={<span className="text-base">{SS[s.ss_status]}</span>} />
            <Stat icon={ListChecks} label="Wishlist items" value={s.wishlist_items} />
            <Stat icon={Receipt} label="Total expenses" value={inr0(s.total_expenses)} />
            <Stat icon={Wallet} label="My pending payments" value={inr0(s.my_pending_payments)} sub={`${s.my_pending_count} open`} />
            <Stat icon={Utensils} label="Potluck dishes" value={s.potluck_total} sub={`${s.potluck_mine} from me`} />
            <Stat icon={CalendarDays} label="Upcoming events" value={s.upcoming_events.length} />
          </div>
          {isAdmin && <Card className="mt-4"><p className="text-sm"><b>{s.payments_awaiting_review}</b> payment proof(s) waiting for your review. <Link to="/payments" className="text-aurora-cyan underline">Open payments</Link></p></Card>}
          <Card className="mt-4">
            <h2 className="mb-3 font-bold">What’s coming up</h2>
            {s.upcoming_events.length ? <ul className="divide-y divide-white/10">{s.upcoming_events.map((e, i) => <li key={i} className="flex justify-between py-2 text-sm"><span>{e.name}</span><span className="text-slate-300">{day(e.date)}</span></li>)}</ul>
              : <Empty title="Nothing scheduled">{isAdmin ? 'Add events in the Admin Panel.' : 'Your admin will add dates soon.'}</Empty>}
          </Card>
        </>
      )}
    </>
  )
}
