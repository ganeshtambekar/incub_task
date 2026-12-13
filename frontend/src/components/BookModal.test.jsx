import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it, vi } from 'vitest'
import BookModal from './BookModal'

const event = {
  id: 1,
  name: 'Rock Night',
  venue: 'Grand Arena',
  ticket_price: 100,
  seats_available: 3,
  starts_at: '2030-06-02T12:00:00Z',
}

const setup = (props = {}) => {
  const onConfirm = vi.fn().mockResolvedValue(undefined)
  const onClose = vi.fn()
  render(<BookModal event={event} onConfirm={onConfirm} onClose={onClose} {...props} />)
  return { onConfirm, onClose, user: userEvent.setup() }
}

describe('BookModal', () => {
  it('starts with one ticket and shows its price', () => {
    setup()
    expect(screen.getByRole('dialog', { name: /rock night/i })).toBeInTheDocument()
    expect(screen.getByLabelText(/number of tickets/i)).toHaveValue(1)
    expect(screen.getByTestId('total')).toHaveTextContent(/100/)
  })

  it('updates the total when tickets are added', async () => {
    const { user } = setup()
    await user.click(screen.getByRole('button', { name: /add one ticket/i }))
    expect(screen.getByLabelText(/number of tickets/i)).toHaveValue(2)
    expect(screen.getByTestId('total')).toHaveTextContent(/200/)
  })

  it('cannot go below one ticket or above the seats available', async () => {
    const { user } = setup()
    expect(screen.getByRole('button', { name: /remove one ticket/i })).toBeDisabled()
    const add = screen.getByRole('button', { name: /add one ticket/i })
    await user.click(add)
    await user.click(add)
    expect(screen.getByLabelText(/number of tickets/i)).toHaveValue(3)
    expect(add).toBeDisabled()
  })

  it('clamps typed values into the allowed range', async () => {
    const { user } = setup()
    const input = screen.getByLabelText(/number of tickets/i)
    await user.clear(input)
    await user.type(input, '99')
    expect(input).toHaveValue(3)
  })

  it('confirms with the chosen number of tickets', async () => {
    const { user, onConfirm } = setup()
    await user.click(screen.getByRole('button', { name: /add one ticket/i }))
    await user.click(screen.getByRole('button', { name: /book 2 tickets/i }))
    expect(onConfirm).toHaveBeenCalledWith(2)
  })

  it('shows the server error and lets the user try again', async () => {
    const onConfirm = vi.fn().mockRejectedValue(new Error('Only 1 seat(s) left for this event'))
    const { user } = setup({ onConfirm })
    await user.click(screen.getByRole('button', { name: /book 1 ticket/i }))
    expect(await screen.findByRole('alert')).toHaveTextContent('Only 1 seat(s) left')
    await waitFor(() => expect(screen.getByRole('button', { name: /book 1 ticket/i })).toBeEnabled())
  })

  it('closes without booking when cancelled', async () => {
    const { user, onClose, onConfirm } = setup()
    await user.click(screen.getByRole('button', { name: /^cancel$/i }))
    expect(onClose).toHaveBeenCalled()
    expect(onConfirm).not.toHaveBeenCalled()
  })
})
