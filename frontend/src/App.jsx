import { Navigate, Route, Routes } from 'react-router-dom'
import { useAuth } from './context/AuthContext'
import { GroupProvider } from './context/GroupContext'
import AppLayout from './layouts/AppLayout'
import Login from './pages/Login'
import Dashboard from './pages/Dashboard'
import Groups from './pages/Groups'
import SecretSanta from './pages/SecretSanta'
import Wishlist from './pages/Wishlist'
import Expenses from './pages/Expenses'
import Payments from './pages/Payments'
import Potluck from './pages/Potluck'
import Trips from './pages/Trips'
import Announcements from './pages/Announcements'
import Profile from './pages/Profile'
import Admin from './pages/Admin'

export default function App() {
  const { user, ready } = useAuth()
  if (!ready) return <p className="p-8 text-slate-300" role="status">Loading…</p>
  if (!user) return <Login />
  return (
    <GroupProvider>
      <Routes>
        <Route element={<AppLayout />}>
          <Route index element={<Dashboard />} />
          <Route path="groups" element={<Groups />} />
          <Route path="secret-santa" element={<SecretSanta />} />
          <Route path="wishlist" element={<Wishlist />} />
          <Route path="expenses" element={<Expenses />} />
          <Route path="payments" element={<Payments />} />
          <Route path="potluck" element={<Potluck />} />
          <Route path="trips" element={<Trips />} />
          <Route path="announcements" element={<Announcements />} />
          <Route path="profile" element={<Profile />} />
          <Route path="admin" element={<Admin />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Route>
      </Routes>
    </GroupProvider>
  )
}
