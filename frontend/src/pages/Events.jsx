import { useCallback, useEffect, useState } from 'react'
import { api } from '../api'
import BookModal from '../components/BookModal'
import EventFilters, { EMPTY_FILTERS, hasActiveFilters } from '../components/EventFilters'
import { EmptyState, ErrorState, Loading } from '../components/StateMessage'
import TicketCard from '../components/TicketCard'
import { useToast } from '../context/ToastContext'

const DEBOUNCE_MS = 300

/** Dashboard: all upcoming events with search, filters and booking. */
export default function Events() {
  const toast = useToast()
  const [filters, setFilters] = useState(EMPTY_FILTERS)
  const [events, setEvents] = useState([])
  const [status, setStatus] = useState('loading') // loading | ready | error
  const [error, setError] = useState('')
  const [booking, setBooking] = useState(null)

  const load = useCallback(async () => {
    setStatus('loading')
    try {
      // Plain list when nothing is filtered, search endpoint otherwise.
      setEvents(hasActiveFilters(filters) ? await api.searchEvents(filters) : await api.listEvents())
      setStatus('ready')
    } catch (err) {
      setError(err.message)
      setStatus('error')
    }
  }, [filters])

  useEffect(() => {
    const timer = setTimeout(load, DEBOUNCE_MS)
    return () => clearTimeout(timer)
  }, [load])

  async function confirmBooking(tickets) {
    const result = await api.bookEvent(booking.id, tickets)
    setEvents((current) => current.map((e) => (e.id === result.event.id ? result.event : e)))
    toast.success(`Booked ${tickets} ticket${tickets === 1 ? '' : 's'} for ${result.event.name}.`)
    setBooking(null)
  }

  return (
    <main className="mx-auto max-w-6xl px-4 py-8">
      <h1 className="text-3xl font-extrabold sm:text-4xl">What is on</h1>
      <p className="mt-1 text-ink-mute">Upcoming events, soonest first.</p>

      <div className="mt-6">
        <EventFilters filters={filters} onChange={setFilters} />
      </div>

      <div className="mt-6" aria-live="polite">
        {status === 'loading' && <Loading label="Loading events" />}
        {status === 'error' && <ErrorState message={error} onRetry={load} />}
        {status === 'ready' && events.length === 0 && (
          <EmptyState title="No events found">
            {hasActiveFilters(filters) ? (
              <button className="btn-ghost mt-2" onClick={() => setFilters(EMPTY_FILTERS)}>
                Clear filters
              </button>
            ) : (
              'Nothing is scheduled yet. Check back soon.'
            )}
          </EmptyState>
        )}
        {status === 'ready' && events.length > 0 && (
          <div className="grid gap-5 xl:grid-cols-2">
            {events.map((event) => (
              <TicketCard key={event.id} event={event} onBook={setBooking} />
            ))}
          </div>
        )}
      </div>

      {booking && <BookModal event={booking} onConfirm={confirmBooking} onClose={() => setBooking(null)} />}
    </main>
  )
}
