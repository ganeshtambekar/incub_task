import { useCallback, useEffect, useState } from 'react'
import { Pencil, Plus, Trash2, Armchair, ShieldOff } from 'lucide-react'
import { api } from '../api'
import AddSeatsModal from '../components/AddSeatsModal'
import CategoryBadge from '../components/CategoryBadge'
import ConfirmDialog from '../components/ConfirmDialog'
import EventFormModal from '../components/EventFormModal'
import { EmptyState, ErrorState, Loading } from '../components/StateMessage'
import { useAuth } from '../context/AuthContext'
import { useToast } from '../context/ToastContext'
import { formatPrice, getEventState } from '../lib/eventStatus'
import { formatDateTime } from '../lib/format'

/** Admin console: add, edit and delete events, and add seats. */
export default function Admin() {
  const { logout } = useAuth()
  const toast = useToast()
  const [events, setEvents] = useState([])
  const [status, setStatus] = useState('loading')
  const [error, setError] = useState('')
  const [dialog, setDialog] = useState(null) // { type: 'create' | 'edit' | 'seats' | 'delete', event? }

  const load = useCallback(async () => {
    setStatus('loading')
    try {
      setEvents(await api.searchEvents({ include_past: true })) // admins also manage past events
      setStatus('ready')
    } catch (err) {
      setError(err.message)
      setStatus('error')
    }
  }, [])

  useEffect(() => {
    load()
  }, [load])

  const close = () => setDialog(null)

  async function save(payload) {
    if (dialog.type === 'create') {
      await api.createEvent(payload)
      toast.success('Event created.')
    } else {
      await api.updateEvent(dialog.event.id, payload)
      toast.success('Event updated.')
    }
    close()
    load()
  }

  async function addSeats(seats) {
    const updated = await api.addSeats(dialog.event.id, seats)
    setEvents((current) => current.map((e) => (e.id === updated.id ? updated : e)))
    toast.success(`Added ${seats} seats to ${updated.name}.`)
    close()
  }

  async function remove() {
    await api.deleteEvent(dialog.event.id)
    setEvents((current) => current.filter((e) => e.id !== dialog.event.id))
    toast.success('Event deleted.')
    close()
  }

  async function revokeAllSessions() {
    await api.logoutAll()
    toast.success('All active sessions revoked. Please log in again.')
    logout()
  }

  return (
    <main className="mx-auto max-w-6xl px-4 py-8">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-3xl font-extrabold sm:text-4xl">Manage events</h1>
          <p className="mt-1 text-ink-mute">Create events, change their details and top up seats.</p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <button className="btn-ghost text-xs" onClick={revokeAllSessions} title="Invalidate every active JWT for this admin account">
            <ShieldOff size={15} aria-hidden="true" /> Revoke all sessions
          </button>
          <button className="btn-primary" onClick={() => setDialog({ type: 'create' })}>
            <Plus size={16} aria-hidden="true" /> New event
          </button>
        </div>
      </div>

      <div className="mt-6">
        {status === 'loading' && <Loading label="Loading events" />}
        {status === 'error' && <ErrorState message={error} onRetry={load} />}
        {status === 'ready' && events.length === 0 && <EmptyState title="No events yet">Use “New event” to add the first one.</EmptyState>}
        {status === 'ready' && events.length > 0 && (
          <div className="overflow-x-auto rounded-2xl bg-white shadow-sm ring-1 ring-ink/10">
            <table className="w-full min-w-[760px] text-left text-sm">
              <thead className="border-b border-ink/10 bg-paper text-ink-mute">
                <tr>
                  <th className="px-4 py-3 font-semibold">Event</th>
                  <th className="px-4 py-3 font-semibold">When</th>
                  <th className="px-4 py-3 font-semibold">Price</th>
                  <th className="px-4 py-3 font-semibold">Seats left</th>
                  <th className="px-4 py-3 text-right font-semibold">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-ink/10">
                {events.map((event) => {
                  const state = getEventState(event)
                  return (
                    <tr key={event.id}>
                      <td className="px-4 py-3">
                        <p className="font-bold">{event.name}</p>
                        <p className="text-xs text-ink-mute">{event.code} · {event.venue}</p>
                        <div className="mt-1"><CategoryBadge category={event.category} /></div>
                      </td>
                      <td className="px-4 py-3">
                        {formatDateTime(event.starts_at)}
                        {state === 'started' && <span className="ml-2 rounded bg-ink/10 px-1.5 py-0.5 text-xs font-semibold text-ink-mute">Past</span>}
                      </td>
                      <td className="px-4 py-3">{formatPrice(event.ticket_price)}</td>
                      <td className="px-4 py-3">
                        {event.seats_available === 0 ? <span className="font-semibold text-danger">Sold out</span> : event.seats_available}
                      </td>
                      <td className="px-4 py-3">
                        <div className="flex justify-end gap-2">
                          <button className="btn-ghost !px-2.5 !py-1.5" onClick={() => setDialog({ type: 'seats', event })} aria-label={`Add seats to ${event.name}`}>
                            <Armchair size={15} aria-hidden="true" /> Seats
                          </button>
                          <button className="btn-ghost !px-2.5 !py-1.5" onClick={() => setDialog({ type: 'edit', event })} aria-label={`Edit ${event.name}`}>
                            <Pencil size={15} aria-hidden="true" /> Edit
                          </button>
                          <button className="btn-danger-ghost !px-2.5 !py-1.5" onClick={() => setDialog({ type: 'delete', event })} aria-label={`Delete ${event.name}`}>
                            <Trash2 size={15} aria-hidden="true" /> Delete
                          </button>
                        </div>
                      </td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {(dialog?.type === 'create' || dialog?.type === 'edit') && <EventFormModal event={dialog.event} onSubmit={save} onClose={close} />}
      {dialog?.type === 'seats' && <AddSeatsModal event={dialog.event} onSubmit={addSeats} onClose={close} />}
      {dialog?.type === 'delete' && (
        <ConfirmDialog
          title={`Delete ${dialog.event.name}?`}
          message="The event and every booking made for it will be permanently removed."
          confirmLabel="Delete event"
          onConfirm={remove}
          onClose={close}
        />
      )}
    </main>
  )
}
