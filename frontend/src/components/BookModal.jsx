import { useState } from 'react'
import { Minus, Plus } from 'lucide-react'
import Modal from './Modal'
import { bookingTotal, clampTickets, formatPrice } from '../lib/eventStatus'
import { formatDateTime } from '../lib/format'

/** Lets the user choose how many tickets to book (1 .. seats available). */
export default function BookModal({ event, onConfirm, onClose }) {
  const [tickets, setTickets] = useState(1)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const max = event.seats_available

  async function submit() {
    setBusy(true)
    setError('')
    try {
      await onConfirm(tickets)
    } catch (err) {
      setError(err.message)
      setBusy(false)
    }
  }

  return (
    <Modal title={`Book ${event.name}`} onClose={onClose}>
      <p className="text-sm text-ink-mute">
        {formatDateTime(event.starts_at)}, {event.venue}
      </p>

      <div className="mt-6 flex items-center justify-between gap-4">
        <label htmlFor="ticket-count" className="font-semibold">
          Number of tickets
        </label>
        <div className="flex items-center gap-1">
          <button
            type="button"
            aria-label="Remove one ticket"
            className="btn-ghost !p-2"
            disabled={tickets <= 1 || busy}
            onClick={() => setTickets(clampTickets(tickets - 1, max))}
          >
            <Minus size={16} />
          </button>
          <input
            id="ticket-count"
            type="number"
            inputMode="numeric"
            min={1}
            max={max}
            value={tickets}
            disabled={busy}
            onChange={(e) => setTickets(clampTickets(e.target.value, max))}
            className="field !w-16 text-center font-semibold"
          />
          <button
            type="button"
            aria-label="Add one ticket"
            className="btn-ghost !p-2"
            disabled={tickets >= max || busy}
            onClick={() => setTickets(clampTickets(tickets + 1, max))}
          >
            <Plus size={16} />
          </button>
        </div>
      </div>
      <p className="mt-2 text-right text-xs text-ink-mute">{max} seats left</p>

      <dl className="mt-5 flex items-baseline justify-between rounded-xl bg-paper px-4 py-3">
        <dt className="text-sm text-ink-mute">
          {tickets} × {formatPrice(event.ticket_price)}
        </dt>
        <dd data-testid="total" className="font-display text-2xl font-extrabold">
          {formatPrice(bookingTotal(event.ticket_price, tickets))}
        </dd>
      </dl>

      {error && (
        <p role="alert" className="mt-4 rounded-lg bg-danger-tint px-3 py-2 text-sm font-medium text-danger">
          {error}
        </p>
      )}

      <div className="mt-6 flex justify-end gap-3">
        <button type="button" className="btn-ghost" onClick={onClose} disabled={busy}>
          Cancel
        </button>
        <button type="button" className="btn-primary" onClick={submit} disabled={busy}>
          {busy ? 'Booking…' : `Book ${tickets} ticket${tickets === 1 ? '' : 's'}`}
        </button>
      </div>
    </Modal>
  )
}
