import { Navigate, useLocation } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'

/** Redirects anonymous visitors to /login and non-admins away from admin pages. */
export default function ProtectedRoute({ children, adminOnly = false }) {
  const { user, isAdmin, ready } = useAuth()
  const location = useLocation()

  if (!ready) return <p className="p-10 text-center text-ink-mute">Loading…</p>
  if (!user) return <Navigate to="/login" replace state={{ from: location.pathname }} />
  if (adminOnly && !isAdmin) return <Navigate to="/events" replace />
  return children
}
