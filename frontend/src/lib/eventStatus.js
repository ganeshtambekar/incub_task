/** Pure helpers describing what a user can do with an event or booking. */

const LOCALE = import.meta.env?.VITE_LOCALE || 'en-IN'
const CURRENCY = import.meta.env?.VITE_CURRENCY || 'INR'

/** 'open' | 'sold_out' | 'started' — "started" wins because it can never be undone. */
export function getEventState(event, now = new Date()) {
  if (new Date(event.starts_at) <= now) return 'started'
  if (event.seats_available <= 0) return 'sold_out'
  return 'open'
}

/** Only confirmed bookings for events that have not started can be cancelled. */
export function canCancelBooking(booking, now = new Date()) {
  return booking.status === 'confirmed' && new Date(booking.event.starts_at) > now
}

/** Turn raw input into a whole number of tickets between 1 and `max`. */
export function clampTickets(raw, max) {
  const parsed = Math.trunc(Number(raw))
  if (!Number.isFinite(parsed) || parsed < 1) return 1
  return Math.max(1, Math.min(parsed, max))
}

const whole = new Intl.NumberFormat(LOCALE, { style: 'currency', currency: CURRENCY, maximumFractionDigits: 0 })
const fractional = new Intl.NumberFormat(LOCALE, { style: 'currency', currency: CURRENCY, minimumFractionDigits: 2 })

export function formatPrice(amount) {
  const value = Number(amount)
  if (value === 0) return 'Free'
  return Number.isInteger(value) ? whole.format(value) : fractional.format(value)
}

/** price x tickets rounded to cents (avoids 0.1 * 3 = 0.30000000000000004). */
export function bookingTotal(price, tickets) {
  return Math.round(price * tickets * 100) / 100
}

const pad = (n) => String(n).padStart(2, '0')

/** ISO instant -> value for <input type="datetime-local"> in the user's timezone. */
export function toDatetimeLocal(iso) {
  const d = new Date(iso)
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(d.getMinutes())}`
}

/** <input type="datetime-local"> value -> ISO instant (UTC) for the API. */
export function fromDatetimeLocal(value) {
  return new Date(value).toISOString()
}
