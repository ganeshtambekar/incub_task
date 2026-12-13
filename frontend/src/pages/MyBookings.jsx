import { useCallback, useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api'
import CategoryBadge from '../components/CategoryBadge'
import ConfirmDialog from '../components/ConfirmDialog'
import { EmptyState, ErrorState, Loading } from '../components/StateMessage'
import { useToast } from '../context/ToastContext'
import { canCancelBooking, formatPrice } from '../lib/eventStatus'
import { formatDateTime } from '../lib/format'

const STATUS_STYLE = {
  confirmed: 'bg-ok-tint text-ok',
  cancelled: 'bg-ink/10 text-ink-mute',
}

function BookingRow({ booking, onCancel }) {
  const { event } = booking
  const cancellable = canCancelBooking(booking)
  const started = new Date(event.starts_at) <= new Date()

  return (
    <li className="ticket">
      <div className={`flex flex-1 flex-col gap-2 p-5 ${booking.status === 'cancelled' ? 'opacity-60' : ''}`}>
        <div className="flex flex-wrap items-center gap-2">
          <CategoryBadge category={event.category} />
          <span className={`rounded-full px-2.5 py-1 text-xs font-bold capitalize ${STATUS_STYLE[booking.status]}`}>{booking.status}</span>
        </div>
        <h3 className="text-xl font-extrabold">{event.name}</h3>
        <p className="text-sm text-ink-mute">
          {formatDateTime(event.starts_at)}, {event.venue}
        </p>
        <p className="text-sm">
          <strong>{booking.tickets}</strong> ticket{booking.tickets === 1 ? '' : 's'} · Total <strong>{formatPrice(booking.total_price)}</strong>
        </p>
        <p className="text-xs text-ink-mute">Booked {formatDateTime(booking.booked_at)} · Reference #{booking.id}</p>
      </div>
      <div className="ticket-stub md:w-48">
        <span aria-hidden="true" className="ticket-notch -top-[11px] left-[-10px] md:-left-[11px] md:-top-2.5" />
        <span aria-hidden="true" className="ticket-notch -top-[11px] right-[-10px] md:bottom-[-10px] md:left-[-11px] md:right-auto md:top-auto" />
        {cancellable ? (
          <button className="btn-danger-ghost w-full" onClick={() => onCancel(booking)}>
            Cancel booking
          </button>
        ) : (
          <p className="text-sm font-semibold text-ink-mute">
            {booking.status === 'cancelled' ? 'Cancelled' : started ? 'Event started' : ''}
          </p>
        )}
      </div>
    </li>
  )
}

export default function MyBookings() {
  const toast = useToast()
  const [bookings, setBookings] = useState([])
  const [status, setStatus] = useState('loading')
  const [error, setError] = useState('')
  const [cancelling, setCancelling] = useState(null)

  const load = useCallback(async () => {
    setStatus('loading')
    try {
      setBookings(await api.myBookings())
      setStatus('ready')
    } catch (err) {
      setError(err.message)
      setStatus('error')
    }
  }, [])

  useEffect(() => {
    load()
  }, [load])

  async function confirmCancel() {
    const updated = await api.cancelBooking(cancelling.id)
    setBookings((current) => current.map((b) => (b.id === updated.id ? updated : b)))
    toast.success(`Cancelled your booking for ${updated.event.name}.`)
    setCancelling(null)
  }

  return (
    <main className="mx-auto max-w-6xl px-4 py-8">
      <h1 className="text-3xl font-extrabold sm:text-4xl">My bookings</h1>
      <p className="mt-1 text-ink-mute">Newest first. You can cancel until the event starts.</p>

      <div className="mt-6">
        {status === 'loading' && <Loading label="Loading bookings" />}
        {status === 'error' && <ErrorState message={error} onRetry={load} />}
        {status === 'ready' && bookings.length === 0 && (
          <EmptyState title="No bookings yet">
            <Link to="/events" className="btn-primary mt-2">
              Find an event
            </Link>
          </EmptyState>
        )}
        {status === 'ready' && bookings.length > 0 && (
          <ul className="space-y-5">
            {bookings.map((b) => (
              <BookingRow key={b.id} booking={b} onCancel={setCancelling} />
            ))}
          </ul>
        )}
      </div>

      {cancelling && (
        <ConfirmDialog
          title="Cancel this booking?"
          message={`Your ${cancelling.tickets} ticket${cancelling.tickets === 1 ? '' : 's'} for ${cancelling.event.name} will be released. This cannot be undone.`}
          confirmLabel="Cancel booking"
          onConfirm={confirmCancel}
          onClose={() => setCancelling(null)}
        />
      )}
    </main>
  )
}
