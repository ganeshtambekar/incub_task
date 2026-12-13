import { useState } from 'react'
import Modal from './Modal'

export default function AddSeatsModal({ event, onSubmit, onClose }) {
  const [seats, setSeats] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  async function submit(e) {
    e.preventDefault()
    setBusy(true)
    setError('')
    try {
      await onSubmit(Number(seats))
    } catch (err) {
      setError(err.message)
      setBusy(false)
    }
  }

  return (
    <Modal title={`Add seats to ${event.name}`} onClose={onClose}>
      <p className="text-sm text-ink-mute">Currently {event.seats_available} seats available.</p>
      <form onSubmit={submit} className="mt-4">
        <label htmlFor="seats" className="label">Seats to add</label>
        <input id="seats" type="number" required min="1" max="100000" step="1" className="field" value={seats} onChange={(e) => setSeats(e.target.value)} />
        {error && <p role="alert" className="mt-3 rounded-lg bg-danger-tint px-3 py-2 text-sm font-medium text-danger">{error}</p>}
        <div className="mt-6 flex justify-end gap-3">
          <button type="button" className="btn-ghost" onClick={onClose} disabled={busy}>Cancel</button>
          <button type="submit" className="btn-primary" disabled={busy}>{busy ? 'Adding…' : 'Add seats'}</button>
        </div>
      </form>
    </Modal>
  )
}
