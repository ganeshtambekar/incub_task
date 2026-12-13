import { Link, Navigate, Route, Routes, useLocation } from 'react-router-dom'
import Navbar from './components/Navbar'
import ProtectedRoute from './components/ProtectedRoute'
import Admin from './pages/Admin'
import Events from './pages/Events'
import Login from './pages/Login'
import MyBookings from './pages/MyBookings'
import Register from './pages/Register'

const AUTH_PATHS = ['/login', '/register']

function NotFound() {
  return (
    <div className="py-24 text-center">
      <h1 className="text-4xl font-extrabold">Page not found</h1>
      <p className="mt-2 text-ink-mute">That page does not exist.</p>
      <Link to="/events" className="btn-primary mt-6">
        See upcoming events
      </Link>
    </div>
  )
}

export default function App() {
  const { pathname } = useLocation()
  const showChrome = !AUTH_PATHS.includes(pathname)

  return (
    <>
      {showChrome && <Navbar />}
      <Routes>
        <Route path="/" element={<Navigate to="/events" replace />} />
        <Route path="/login" element={<Login />} />
        <Route path="/register" element={<Register />} />
        <Route
          path="/events"
          element={
            <ProtectedRoute>
              <Events />
            </ProtectedRoute>
          }
        />
        <Route
          path="/bookings"
          element={
            <ProtectedRoute>
              <MyBookings />
            </ProtectedRoute>
          }
        />
        <Route
          path="/admin"
          element={
            <ProtectedRoute adminOnly>
              <Admin />
            </ProtectedRoute>
          }
        />
        <Route path="*" element={<NotFound />} />
      </Routes>
    </>
  )
}
