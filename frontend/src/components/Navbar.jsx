import { NavLink, Link } from 'react-router-dom'
import { LogOut, Ticket } from 'lucide-react'
import { useAuth } from '../context/AuthContext'

const linkClass = ({ isActive }) =>
  `rounded-md px-3 py-1.5 text-sm font-semibold transition-colors ${
    isActive ? 'bg-white/15 text-white' : 'text-white/70 hover:bg-white/10 hover:text-white'
  }`

export default function Navbar() {
  const { user, isAdmin, logout } = useAuth()
  return (
    <header className="bg-ink text-white">
      <div className="mx-auto flex max-w-6xl flex-wrap items-center gap-x-6 gap-y-2 px-4 py-3">
        <Link to="/events" className="flex items-center gap-2 font-display text-xl font-extrabold">
          <Ticket className="text-spot" size={22} aria-hidden="true" />
          Boxoffice
        </Link>
        {user && (
          <nav aria-label="Main" className="flex flex-1 items-center gap-1">
            <NavLink to="/events" className={linkClass}>
              Events
            </NavLink>
            <NavLink to="/bookings" className={linkClass}>
              My bookings
            </NavLink>
            {isAdmin && (
              <NavLink to="/admin" className={linkClass}>
                Manage events
              </NavLink>
            )}
          </nav>
        )}
        {user && (
          <div className="ml-auto flex items-center gap-3 text-sm">
            <span className="hidden text-white/70 sm:inline">
              {user.full_name}
              {isAdmin && <span className="ml-2 rounded bg-spot px-1.5 py-0.5 text-xs font-bold text-ink">Admin</span>}
            </span>
            <button onClick={logout} className="inline-flex items-center gap-1.5 rounded-md px-2 py-1.5 font-semibold text-white/80 hover:bg-white/10 hover:text-white">
              <LogOut size={16} aria-hidden="true" /> Log out
            </button>
          </div>
        )}
      </div>
    </header>
  )
}
