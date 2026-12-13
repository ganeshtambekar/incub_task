import { MapPin } from 'lucide-react'
import CategoryBadge from './CategoryBadge'
import { formatPrice, getEventState } from '../lib/eventStatus'
import { eventDateParts } from '../lib/format'

const LOW_STOCK = 10

const BUTTON_LABEL = { open: 'Book tickets', sold_out: 'Sold out', started: 'Already started' }

function seatsNote(event, state) {
  if (state === 'started') return 'Booking closed'
  if (state === 'sold_out') return 'No seats left'
  return event.seats_available <= LOW_STOCK ? `Only ${event.seats_available} left` : `${event.seats_available} seats left`
}

/** An event rendered as a ticket: details on the body, date and booking on the stub. */
export default function TicketCard({ event, onBook }) {
  const state = getEventState(event)
  const when = eventDateParts(event.starts_at)
  const lowStock = state === 'open' && event.seats_available <= LOW_STOCK

  return (
    <article className="ticket" aria-label={event.name}>
      <div className="flex flex-1 flex-col gap-3 p-5">
        <CategoryBadge category={event.category} />
        <h3 className="text-xl font-extrabold leading-tight">{event.name}</h3>
        <p className="flex items-center gap-1.5 text-sm text-ink-mute">
          <MapPin size={15} aria-hidden="true" /> {event.venue}
        </p>
        <p className="mt-auto font-display text-2xl font-extrabold">{formatPrice(event.ticket_price)}</p>
      </div>

      <div className="ticket-stub">
        <span aria-hidden="true" className="ticket-notch -top-[11px] left-[-10px] md:-left-[11px] md:-top-2.5" />
        <span aria-hidden="true" className="ticket-notch -top-[11px] right-[-10px] md:bottom-[-10px] md:left-[-11px] md:right-auto md:top-auto" />
        <div className="md:mb-1">
          <p className="text-xs font-semibold text-ink-mute">{when.weekday}</p>
          <p className="font-display text-4xl font-extrabold leading-none">{when.day}</p>
          <p className="text-sm font-semibold">
            {when.month} {when.year}
          </p>
          <p className="mt-1 text-xs text-ink-mute">{when.time}</p>
        </div>
        <div className="flex flex-col items-end gap-2 md:items-center">
          <p className={`text-xs font-bold ${lowStock ? 'text-amber-700' : 'text-ink-mute'}`}>{seatsNote(event, state)}</p>
          <button type="button" className="btn-primary" disabled={state !== 'open'} onClick={() => onBook(event)}>
            {BUTTON_LABEL[state]}
          </button>
        </div>
      </div>
    </article>
  )
}
