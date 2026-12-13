import { describe, expect, it } from 'vitest'
import {
  bookingTotal,
  canCancelBooking,
  clampTickets,
  formatPrice,
  fromDatetimeLocal,
  getEventState,
  toDatetimeLocal,
} from './eventStatus'

const NOW = new Date('2030-06-01T12:00:00Z')
const future = '2030-06-02T12:00:00Z'
const past = '2030-05-31T12:00:00Z'

describe('getEventState', () => {
  it('is open when the event is in the future and has seats', () => {
    expect(getEventState({ starts_at: future, seats_available: 5 }, NOW)).toBe('open')
  })
  it('is sold_out when no seats remain', () => {
    expect(getEventState({ starts_at: future, seats_available: 0 }, NOW)).toBe('sold_out')
  })
  it('is started once the start time has passed, even if seats remain', () => {
    expect(getEventState({ starts_at: past, seats_available: 5 }, NOW)).toBe('started')
  })
  it('treats the exact start instant as started', () => {
    expect(getEventState({ starts_at: NOW.toISOString(), seats_available: 5 }, NOW)).toBe('started')
  })
  it('prefers started over sold_out', () => {
    expect(getEventState({ starts_at: past, seats_available: 0 }, NOW)).toBe('started')
  })
})

describe('canCancelBooking', () => {
  it('allows cancelling a confirmed booking for a future event', () => {
    expect(canCancelBooking({ status: 'confirmed', event: { starts_at: future } }, NOW)).toBe(true)
  })
  it('refuses cancelled bookings', () => {
    expect(canCancelBooking({ status: 'cancelled', event: { starts_at: future } }, NOW)).toBe(false)
  })
  it('refuses bookings whose event has started', () => {
    expect(canCancelBooking({ status: 'confirmed', event: { starts_at: past } }, NOW)).toBe(false)
  })
})

describe('clampTickets', () => {
  it('keeps valid whole numbers', () => expect(clampTickets('3', 10)).toBe(3))
  it('never goes below 1', () => {
    expect(clampTickets('0', 10)).toBe(1)
    expect(clampTickets('-4', 10)).toBe(1)
  })
  it('never exceeds the seats available', () => expect(clampTickets('50', 4)).toBe(4))
  it('falls back to 1 for non-numeric input', () => {
    expect(clampTickets('abc', 10)).toBe(1)
    expect(clampTickets('', 10)).toBe(1)
  })
  it('drops fractions', () => expect(clampTickets('2.9', 10)).toBe(2))
})

describe('prices', () => {
  it('shows free events as Free', () => expect(formatPrice(0)).toBe('Free'))
  it('formats whole and fractional amounts', () => {
    expect(formatPrice(1499)).toMatch(/1,499$/)
    expect(formatPrice(35.5)).toMatch(/35\.50$/)
  })
  it('computes totals without float drift', () => {
    expect(bookingTotal(19.99, 3)).toBe(59.97)
    expect(bookingTotal(0.1, 3)).toBe(0.3)
  })
})

describe('datetime-local helpers', () => {
  it('round-trips an instant through the form representation', () => {
    const iso = '2030-05-01T10:30:00.000Z'
    expect(fromDatetimeLocal(toDatetimeLocal(iso))).toBe(iso)
  })
  it('produces the yyyy-MM-ddTHH:mm shape inputs expect', () => {
    expect(toDatetimeLocal('2030-05-01T10:30:00Z')).toMatch(/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}$/)
  })
})
