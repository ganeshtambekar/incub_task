import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it, vi } from 'vitest'
import TicketCard from './TicketCard'

const base = {
  id: 7,
  code: 'CONC-1',
  name: 'Rock Night',
  venue: 'Grand Arena',
  category: 'concert',
  ticket_price: 499,
  seats_available: 40,
  starts_at: new Date(Date.now() + 3 * 86400000).toISOString(),
}

const renderCard = (overrides = {}, onBook = vi.fn()) => {
  render(<TicketCard event={{ ...base, ...overrides }} onBook={onBook} />)
  return onBook
}

describe('TicketCard', () => {
  it('shows the event details', () => {
    renderCard()
    expect(screen.getByRole('heading', { name: 'Rock Night' })).toBeInTheDocument()
    expect(screen.getByText('Grand Arena')).toBeInTheDocument()
    expect(screen.getByText(/40 seats left/)).toBeInTheDocument()
  })

  it('lets the user book an open event', async () => {
    const onBook = renderCard()
    await userEvent.click(screen.getByRole('button', { name: /book tickets/i }))
    expect(onBook).toHaveBeenCalledWith(expect.objectContaining({ id: 7 }))
  })

  it('warns when only a few seats remain', () => {
    renderCard({ seats_available: 3 })
    expect(screen.getByText('Only 3 left')).toBeInTheDocument()
  })

  it('disables booking when the event is sold out', () => {
    renderCard({ seats_available: 0 })
    expect(screen.getByRole('button', { name: /sold out/i })).toBeDisabled()
  })

  it('disables booking when the event has already started', () => {
    renderCard({ starts_at: new Date(Date.now() - 60000).toISOString() })
    expect(screen.getByRole('button', { name: /already started/i })).toBeDisabled()
  })
})
