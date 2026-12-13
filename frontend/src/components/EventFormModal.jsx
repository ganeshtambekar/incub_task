import { useState } from 'react'
import Modal from './Modal'
import { CATEGORY_OPTIONS } from './CategoryBadge'
import { fromDatetimeLocal, toDatetimeLocal } from '../lib/eventStatus'

const blank = { code: '', name: '', venue: '', category: 'concert', starts_at: '', ticket_price: '', seats_available: '' }

/** Create (no `event`) or edit (with `event`) form. Seats are only set on create. */
export default function EventFormModal({ event, onSubmit, onClose }) {
  const editing = Boolean(event)
  const [form, setForm] = useState(
    editing ? { ...event, starts_at: toDatetimeLocal(event.starts_at), ticket_price: String(event.ticket_price) } : blank,
  )
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  const set = (field) => (e) => setForm({ ...form, [field]: e.target.value })

  async function submit(e) {
    e.preventDefault()
    setBusy(true)
    setError('')
    const payload = {
      code: form.code,
      name: form.name,
      venue: form.venue,
      category: form.category,
      starts_at: fromDatetimeLocal(form.starts_at),
      ticket_price: Number(form.ticket_price),
    }
    if (!editing) payload.seats_available = Number(form.seats_available)
    try {
      await onSubmit(payload)
    } catch (err) {
      setError(err.message)
      setBusy(false)
    }
  }

  return (
    <Modal title={editing ? `Edit ${event.name}` : 'New event'} onClose={onClose} wide>
      <form onSubmit={submit} className="grid gap-4 sm:grid-cols-2">
        <div>
          <label htmlFor="f-code" className="label">Event code</label>
          <input id="f-code" required maxLength={32} pattern="[A-Za-z0-9_\-]+" title="Letters, numbers, - and _ only" className="field" value={form.code} onChange={set('code')} />
        </div>
        <div>
          <label htmlFor="f-category" className="label">Category</label>
          <select id="f-category" className="field" value={form.category} onChange={set('category')}>
            {CATEGORY_OPTIONS.map((c) => (
              <option key={c.value} value={c.value}>{c.label}</option>
            ))}
          </select>
        </div>
        <div className="sm:col-span-2">
          <label htmlFor="f-name" className="label">Name</label>
          <input id="f-name" required maxLength={200} className="field" value={form.name} onChange={set('name')} />
        </div>
        <div className="sm:col-span-2">
          <label htmlFor="f-venue" className="label">Venue</label>
          <input id="f-venue" required maxLength={200} className="field" value={form.venue} onChange={set('venue')} />
        </div>
        <div>
          <label htmlFor="f-start" className="label">Date and time</label>
          <input id="f-start" type="datetime-local" required className="field" value={form.starts_at} onChange={set('starts_at')} />
        </div>
        <div>
          <label htmlFor="f-price" className="label">Ticket price</label>
          <input id="f-price" type="number" required min="0" step="0.01" className="field" value={form.ticket_price} onChange={set('ticket_price')} />
        </div>
        {!editing && (
          <div>
            <label htmlFor="f-seats" className="label">Seats available</label>
            <input id="f-seats" type="number" required min="0" step="1" className="field" value={form.seats_available} onChange={set('seats_available')} />
          </div>
        )}
        {error && (
          <p role="alert" className="rounded-lg bg-danger-tint px-3 py-2 text-sm font-medium text-danger sm:col-span-2">{error}</p>
        )}
        <div className="flex justify-end gap-3 sm:col-span-2">
          <button type="button" className="btn-ghost" onClick={onClose} disabled={busy}>Cancel</button>
          <button type="submit" className="btn-primary" disabled={busy}>
            {busy ? 'Saving…' : editing ? 'Save changes' : 'Create event'}
          </button>
        </div>
      </form>
    </Modal>
  )
}
